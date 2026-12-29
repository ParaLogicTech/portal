import frappe
from crm.crm.doctype.sales_person.sales_person import get_sales_person_from_user
from erpnext.controllers.selling_controller import SellingController
from frappe import _
from frappe.model.document import Document
from frappe.model.mapper import get_mapped_doc
from frappe.utils import cint, flt, getdate

from portal.permissions import hide_prices_before_print, is_system_user
from portal.utils import is_pricing_rule_free_item, notify_portal_users


class Cart(SellingController):
	def __init__(self, *args, **kwargs):
		super().__init__(*args, **kwargs)
		self.status_map = [
			["Draft", None],
			["To Receive", "eval:self.order_confirmed"],
			["Ordered", "has_sales_order_or_invoice"],
			["Cancelled", "eval:self.docstatus==2"],
		]

	def onload(self):
		super().onload()
		if self.docstatus == 1:
			self.set_onload("has_active_sales_order", bool(get_active_sales_order(self.name)))

	def get_feed(self):
		return None

	def before_print(self, print_settings=None):
		super().before_print(print_settings)
		hide_prices_before_print(self)

	def validate(self):
		self.set_transaction_date()
		self.clear_outdated_prices()
		self.clear_unpermitted_address_and_contact()
		self.validate_added_items()
		super().validate()
		self.set_is_customer_cart()
		self.set_sales_person_from_user()
		self.validate_order_confirmed()

		self.sort_items()

		self.set_status()
		self.set_title()

	def on_update(self):
		if self.flags.previous_status and self.flags.previous_status != self.status and self.status == "Draft":
			self.publish_cart_available()

	def on_change(self):
		if self.is_customer_cart:
			notify_portal_users(self, [self.owner])

	def after_insert(self):
		self.publish_cart_available()

	def before_submit(self):
		super().before_submit()
		self.validate_order_confirmed_before_submit()

	def on_cancel(self):
		self.update_status_on_cancel()
		self.db_set("order_confirmed", 0)

	def set_title(self):
		self.title = self.customer_name or self.customer

	def set_is_customer_cart(self):
		self.is_customer_cart = cint(not is_system_user(self.owner))

	def set_sales_person_from_user(self):
		if not self.get("sales_person"):
			self.sales_person = get_sales_person_from_user()

	def set_transaction_date(self):
		if not is_system_user():
			self.transaction_date = getdate()

	def clear_outdated_prices(self):
		# When a user can't write prices, frappe has put back the saved ones by now, even if they were cleared
		if self.has_permlevel_access_to("selling_price_list", permission_type="write"):
			return

		previous = self.get_doc_before_save()
		customer_changed = not previous or self.customer != previous.customer
		if customer_changed:
			self.clear_customer_defaults()

		previous_rows = {d.name: d for d in previous.get("items")} if previous else {}
		for row in self.get("items"):
			previous_row = previous_rows.get(row.name)
			if not previous_row or row.item_code != previous_row.item_code:
				for df in row.meta.get_high_permlevel_fields():
					row.set(df.fieldname, None)
			elif customer_changed or row.uom != previous_row.uom:
				self.clear_row_rates(row)

	def clear_customer_defaults(self):
		# Only empty fields are filled from the customer, and a new cart starts with the site's currency and price list
		self.currency = None
		self.conversion_rate = None
		self.selling_price_list = None
		self.plc_conversion_rate = None
		self.tax_category = None
		self.territory = None

	def clear_row_rates(self, row):
		row.price_list_rate = None
		row.rate = None
		row.discount_percentage = None
		row.discount_amount = None
		row.margin_rate_or_amount = None

	def clear_unpermitted_address_and_contact(self):
		if is_system_user():
			return

		# Empty fields get the customer's defaults in set_missing_values
		for doctype, fieldname in (
			("Address", "customer_address"),
			("Address", "shipping_address_name"),
			("Contact", "contact_person"),
		):
			if self.get(fieldname) and not frappe.has_permission(doctype, doc=self.get(fieldname)):
				self.set(fieldname, None)

		# Customers don't choose the company's address
		self.company_address = None

	def validate_added_items(self):
		# Items that a sales person added can stay
		if is_system_user():
			return

		for row in self.get("items"):
			if row.is_new() and not row.is_free_item and not frappe.has_permission("Item", doc=row.item_code):
				frappe.throw(_("Item {0} is not available").format(row.item_code), exc=frappe.PermissionError)

	def set_missing_lead_customer_details(self):
		if self.customer and not self.contact_person:
			self.contact_person = get_portal_user_contact(self.customer)

		# Taxes can't be edited in the portal, so they follow the cart's customer and address
		if self.customer:
			self.tax_category = None
			self.taxes_and_charges = None
			self.taxes = []

		super().set_missing_lead_customer_details()

	def set_missing_taxes(self):
		# Also for carts that aren't new
		self.append_taxes_from_master()

	def validate_order_confirmed(self):
		if self.order_confirmed and not self.get("items"):
			frappe.throw(_("Cannot Confirm Order because Cart is empty"))

	def validate_order_confirmed_before_submit(self):
		if not self.order_confirmed:
			frappe.throw(_("Cannot submit because Order is not confirmed"))

	def validate_can_modify(self):
		if self.docstatus == 1:
			frappe.throw(_("Cannot modify submitted Cart"))
		if self.docstatus == 2:
			frappe.throw(_("Cannot modify cancelled Cart"))
		if self.order_confirmed:
			frappe.throw(_("Cannot modify confirmed order cart"))

	def validate_item_row(self, row):
		# do not validate if row is unchanged and draft
		if not row.is_new() and self.docstatus == 0:
			previous_item_code, previous_qty, previous_uom, previous_rate = row.db_get(["item_code", "qty", "uom", "rate"])
			if (
				previous_item_code == row.item_code
				and flt(previous_qty, row.precision("qty")) == flt(row.qty, row.precision("qty"))
				and previous_uom == row.uom
				and flt(previous_rate, row.precision("rate")) == flt(row.rate, row.precision("rate"))
			):
				return

		super().validate_item_row(row)

	def publish_cart_available(self):
		frappe.publish_realtime(
			"cart_available",
			{
				"name": self.name,
				"is_customer_cart": self.is_customer_cart,
				"customer": self.customer,
			},
			doctype="Customer",
			docname=self.customer,
			after_commit=True,
		)

	def has_sales_order_or_invoice(self):
		if self.docstatus != 1:
			return False

		so = frappe.db.get_value("Sales Order", {"cart": self.name, "docstatus": ["!=", 0]})
		return so or False

	def get_item_row(self, item_code, add_row_if_missing=False, row_id=None):
		row = None
		item_rows = self.get_editable_item_rows(item_code)

		if row_id:
			for d in item_rows:
				if d.name == row_id:
					row = d
					break

		if not row:
			priority_rows = [d for d in item_rows if not d.get("is_free_item")]
			if priority_rows:
				row = priority_rows[0]
			elif item_rows:
				row = item_rows[0]

		if not row and add_row_if_missing:
			row = self.append("items", frappe.new_doc("Cart Item"))
			row.item_code = item_code

		return row

	def remove_item_row(self, item_code):
		to_remove = self.get_editable_item_rows(item_code)
		if to_remove:
			for d in to_remove:
				self.remove(d)

			for i, d in enumerate(self.get("items")):
				d.idx = i + 1

	def get_editable_item_rows(self, item_code):
		return [d for d in self.get("items") if d.item_code == item_code and not is_pricing_rule_free_item(d)]

	def set_status(self, update=False, status=None, update_modified=True):
		if self.is_new():
			self.flags.previous_status = self.status
		else:
			self.flags.previous_status = self.db_get("status")

		super().set_status(update=update, status=status, update_modified=update_modified)


def get_portal_user_contact(customer):
	portal_users = frappe.get_cached_doc("Customer", customer).portal_users
	contact = next((d.user_contact for d in portal_users if d.user == frappe.session.user), None)

	# If its link to the customer was removed, the primary contact is used
	if contact and frappe.has_permission("Contact", "read", doc=contact):
		return contact


def validate_item_uom(item_code, uom):
	item_doc = frappe.get_cached_doc("Item", item_code)
	has_uom = any(d.uom for d in item_doc.uoms if d.uom == uom)
	if not has_uom:
		frappe.throw(_("UOM {0} not allowed for Item {1}").format(uom, item_code))


@frappe.whitelist()
def make_sales_order(source_name: str, target_doc: str | Document | None = None):
	frappe.has_permission("Cart", "read", doc=source_name, throw=True)

	sales_order = get_active_sales_order(source_name)
	if sales_order:
		frappe.throw(_("{0} already exists against {1}").format(
			frappe.get_desk_link("Sales Order", sales_order), frappe.get_desk_link("Cart", source_name),
		))

	return _make_sales_order(source_name, target_doc=target_doc)


def get_active_sales_order(cart):
	return frappe.db.get_value("Sales Order", {"cart": cart, "docstatus": ["<", 2]})


def _make_sales_order(source_name, target_doc=None, ignore_permissions=False):
	def set_missing_values(source, target):
		if source.sales_person:
			target.sales_team = []
			target.append("sales_team", {
				"sales_person": source.sales_person,
				"allocated_percentage": 100,
			})

		# Sales Order takes its delivery date from its items
		for d in target.items:
			d.delivery_date = source.delivery_date

		# Cart has no has_stin and is taxed, so its Sales Order is too
		if source.get("taxes") and target.meta.has_field("has_stin"):
			target.has_stin = 1

		target.ignore_pricing_rule = 1
		target.flags.ignore_permissions = ignore_permissions
		target.run_method("postprocess_after_mapping")

	return get_mapped_doc("Cart", source_name, {
		"Cart": {
			"doctype": "Sales Order",
			"validation": {
				"docstatus": ["=", 1],
			},
			"field_map": {
				"remarks": "remarks",
				"delivery_date": "delivery_date",
				"name": "cart",
			},
		},
		"Cart Item": {
			"doctype": "Sales Order Item",
			"field_map": {
				"name": "cart_item",
			},
		},
		"Sales Taxes and Charges": {
			"doctype": "Sales Taxes and Charges",
			"add_if_empty": True,
		},
	}, target_doc, set_missing_values, ignore_permissions=ignore_permissions)


def on_doctype_update():
	frappe.db.add_index("Cart", ["customer", "status"])
