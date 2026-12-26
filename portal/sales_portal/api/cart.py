from datetime import date

import frappe
from erpnext.stock.get_item_details import get_conversion_factor
from frappe import _
from frappe.utils import cast, cint, flt, getdate

from portal.permissions import (
	are_item_prices_hidden,
	check_cart_permission,
	check_order_permission,
	is_system_user,
	remove_prices_from_transaction,
)
from portal.sales_portal.doctype.cart.cart import _make_sales_order, validate_item_uom
from portal.utils import (
	get_sales_portal_company,
	is_pricing_rule_free_item,
	set_is_mix_and_match_for_line_items,
	set_print_pricing_rule_descriptions,
	set_thumbnail_for_line_items,
)


@frappe.whitelist(allow_website=True)
def get_cart(customer: str | None = None, cart_id: str | None = None):
	cart_doc = get_cart_doc(customer, cart_id)
	return get_output(cart_doc)


def get_cart_doc(customer=None, cart_id=None):
	if not customer and not cart_id:
		frappe.throw(_("Customer or Cart ID is required"))

	cart_doc = None

	if cart_id:
		cart_doc = get_cart_by_id(cart_id)

	if not cart_doc and customer:
		cart_doc = get_cart_by_customer(customer, check_customer_exists=True)

	if not cart_doc:
		cart_doc = make_cart_doc(customer=customer)

	return cart_doc


def get_cart_by_customer(customer, check_customer_exists=False):
	if not customer:
		return None

	if check_customer_exists and not frappe.db.exists("Customer", customer):
		frappe.throw(_("Customer {0} does not exist").format(customer), exc=frappe.DoesNotExistError)

	filters = {
		"customer": customer,
		"status": "Draft",
		"docstatus": 0,
		"is_customer_cart": cint(not is_system_user()),
	}
	if not is_system_user():
		filters["owner"] = frappe.session.user

	carts = frappe.get_list(
		"Cart",
		filters=filters,
		fields=["name", "owner"],
		order_by="creation desc",
		ignore_permissions=not is_system_user(),
	)

	cart_same_owner = [d for d in carts if d.owner == frappe.session.user]

	cart_id = None
	if cart_same_owner:
		cart_id = cart_same_owner[0].name
	elif carts:
		cart_id = carts[0].name

	if not cart_id:
		return None

	return get_cart_by_id(cart_id)


def get_cart_by_id(cart_id):
	if not cart_id:
		return None

	try:
		cart_doc = frappe.get_doc("Cart", cart_id)
		check_cart_permission(cart_doc)
		if cart_doc.docstatus == 0 and cart_doc.status == "Draft":
			return cart_doc

	except frappe.DoesNotExistError:
		return None


def make_cart_doc(customer):
	cart_doc = frappe.new_doc("Cart")
	cart_doc.company = get_sales_portal_company()
	cart_doc.customer = customer
	if customer:
		cart_doc.clear_customer_defaults()

	process_cart(cart_doc, for_save=False)
	return cart_doc


@frappe.whitelist(allow_website=True)
def change_cart_customer(customer: str | None, cart_id: str | None):
	if not cart_id:
		frappe.throw(_("Cart ID is required"))
	if not customer:
		frappe.throw(_("Customer is required"))

	cart_doc = get_cart_by_id(cart_id)
	if not cart_doc:
		frappe.throw(_("Cart {0} does not exist").format(cart_id), exc=frappe.DoesNotExistError)

	cart_doc.customer = customer
	cart_doc.customer_address = None
	cart_doc.contact_person = None
	cart_doc.clear_customer_defaults()

	for row in cart_doc.items:
		cart_doc.clear_row_rates(row)
		row.pricing_rules = None

	return update_cart(cart_doc)


@frappe.whitelist(allow_website=True)
def update_item_qty(
	item_code: str | None,
	qty: float | None,
	uom: str | None = None,
	customer: str | None = None,
	cart_id: str | None = None,
	row_id: str | None = None,
):
	# Validate arguments
	if not item_code:
		frappe.throw(_("Item Code not provided"))
	if not frappe.db.exists("Item", item_code):
		frappe.throw(_("Item {0} does not exists").format(item_code))

	cart_doc = get_cart_doc(customer, cart_id)
	cart_doc.validate_can_modify()

	_update_item_qty(cart_doc, item_code, qty, uom, row_id=row_id)

	return update_cart(cart_doc)


def _update_item_qty(cart_doc, item_code, qty, uom, row_id=None):
	qty = flt(qty)
	qty = max(qty, 0)

	if uom:
		validate_item_uom(item_code, uom)

	if qty > 0:
		# Add Item or Change Qty/UOM
		row = cart_doc.get_item_row(item_code, add_row_if_missing=True, row_id=row_id)
		row.qty = qty
		if uom:
			row.uom = uom
		elif not row.uom:
			item_doc = frappe.get_cached_doc("Item", item_code)
			row.uom = item_doc.sales_uom or item_doc.stock_uom

		previous_conversion_factor = row.conversion_factor
		row.conversion_factor = get_conversion_factor(item_code, row.uom).get("conversion_factor")

		if flt(previous_conversion_factor, 9) != flt(row.conversion_factor, 9):
			cart_doc.clear_row_rates(row)
	else:
		# Remove Item
		cart_doc.remove_item_row(item_code)


@frappe.whitelist(allow_website=True)
def update_item_value(
	item_code: str,
	fieldname: str,
	value: float | None,
	customer: str | None = None,
	cart_id: str | None = None,
	row_id: str | None = None,
):
	allowed_fields = ["rate", "discount_percentage"]
	meta = frappe.get_meta("Cart Item")
	if fieldname not in allowed_fields or not meta.has_field(fieldname):
		frappe.throw(_("Field {0} not allowed").format(fieldname))

	cart_doc = get_cart_doc(customer, cart_id)
	cart_doc.validate_can_modify()

	_update_item_value(cart_doc, item_code, fieldname, value, row_id=row_id)

	return update_cart(cart_doc)


def _update_item_value(cart_doc, item_code, fieldname, value, row_id=None):
	row = cart_doc.get_item_row(item_code, add_row_if_missing=True, row_id=row_id)
	if not row:
		return

	if not row.has_permlevel_access_to(fieldname, permission_type="write"):
		return

	df = frappe.get_meta("Cart Item").get_field(fieldname) or frappe._dict()
	value = cast(df.fieldtype, value)
	row.set(fieldname, value)

	if fieldname == "rate":
		if flt(row.price_list_rate):
			if flt(row.rate) > flt(row.price_list_rate):
				row.discount_percentage = 0
				row.discount_amount = 0
				row.margin_type = "Amount"
				row.margin_rate_or_amount = flt(
					row.rate - row.price_list_rate,
					row.precision("margin_rate_or_amount"),
				)
				row.rate_with_margin = row.rate
			else:
				row.discount_percentage = (1 - flt(row.rate) / flt(row.price_list_rate)) * 100.0
				row.discount_amount = flt(row.price_list_rate) - flt(row.rate)
				row.margin_rate_or_amount = 0
				row.rate_with_margin = 0
	elif fieldname == "discount_percentage":
		row.rate = None
		row.margin_rate_or_amount = None
		row.discount_amount = None


@frappe.whitelist(allow_website=True)
def update_cart_value(
	fieldname: str,
	value: str | date | None,
	customer: str | None = None,
	cart_id: str | None = None,
):
	allowed_fields = ["delivery_date", "customer_address", "contact_person", "remarks", "po_no", "po_date"]
	meta = frappe.get_meta("Cart")
	if fieldname not in allowed_fields or not meta.has_field(fieldname):
		frappe.throw(_("Field {0} not allowed").format(fieldname))

	cart_doc = get_cart_doc(customer, cart_id)
	cart_doc.validate_can_modify()

	_update_cart_value(cart_doc, fieldname, value)

	return update_cart(cart_doc)


def _update_cart_value(cart_doc, fieldname, value):
	df = frappe.get_meta("Cart").get_field(fieldname) or frappe._dict()
	# An empty date would be cast to 0001-01-01
	value = cast(df.fieldtype, value) if value else None
	cart_doc.set(fieldname, value)


@frappe.whitelist(allow_website=True)
def clear_cart(customer: str | None = None, cart_id: str | None = None):
	cart_doc = get_cart_doc(customer, cart_id)
	cart_doc.validate_can_modify()

	_clear_cart(cart_doc)

	return update_cart(cart_doc)


def _clear_cart(cart_doc):
	cart_doc.sales_person = None
	cart_doc.items = []


@frappe.whitelist(allow_website=True)
def reorder_items(sales_order: str, customer: str | None = None, cart_id: str | None = None):
	cart_doc = get_cart_doc(customer, cart_id)
	cart_doc.validate_can_modify()

	sales_order_doc = frappe.get_doc("Sales Order", sales_order)
	check_order_permission(sales_order_doc)

	no_of_items_added = 0
	unavailable_items = []
	for d in sales_order_doc.get("items"):
		if not d.item_code or is_pricing_rule_free_item(d):
			continue
		if cart_doc.get_item_row(d.item_code):
			continue
		if not can_order_item(d.item_code):
			if d.item_name not in unavailable_items:
				unavailable_items.append(d.item_name)
			continue

		_update_item_qty(cart_doc, d.item_code, d.qty, d.uom)
		no_of_items_added += 1

	out = update_cart(cart_doc)
	out["no_of_items_added"] = no_of_items_added
	out["unavailable_items"] = unavailable_items
	out["sales_order"] = sales_order_doc.name

	return out


def can_order_item(item_code):
	if frappe.get_cached_value("Item", item_code, "disabled"):
		return False

	return is_system_user() or frappe.has_permission("Item", doc=item_code)


@frappe.whitelist(allow_website=True)
def place_order(customer: str | None = None, cart_id: str | None = None):
	if not cart_id and not customer:
		frappe.throw(_("Customer or Cart ID is required to place an order"))

	if cart_id:
		cart_doc = get_cart_by_id(cart_id)
		if not cart_doc:
			frappe.throw(_("The Cart is no longer available"), exc=frappe.DoesNotExistError)
	else:
		cart_doc = get_cart_doc(customer=customer)

	cart_doc.validate_can_modify()

	cart_doc.order_confirmed = 1
	process_cart(cart_doc, for_save=True)
	cart_doc.submit()

	sales_order = _make_sales_order(cart_doc.name, ignore_permissions=True)
	sales_order.flags.ignore_mandatory = True
	sales_order.save()

	new_cart_doc = get_cart_doc(customer)
	out = get_output(new_cart_doc)
	out["sales_order"] = sales_order.name

	return out


def update_cart(cart_doc):
	process_cart(cart_doc, for_save=True)
	cart_doc.save()
	return get_output(cart_doc)


def process_cart(cart_doc, for_save):
	check_cart_permission(cart_doc, "write" if for_save else "read")

	cart_doc.transaction_date = getdate()

	if not for_save:
		cart_doc.run_method("set_missing_values")
		cart_doc.run_method("calculate_taxes_and_totals")


def get_output(cart_doc):
	from portal.sales_portal.api.customers import get_customer_addresses, get_customer_contacts

	if are_item_prices_hidden(cart_doc.customer):
		remove_prices_from_transaction(cart_doc)

	cart_dict = cart_doc.as_dict()
	set_thumbnail_for_line_items(cart_dict)
	set_is_mix_and_match_for_line_items(cart_dict)
	set_print_pricing_rule_descriptions(cart_doc, cart_dict)

	return {
		"doc": cart_dict,
		"addresses": get_customer_addresses(cart_doc.customer),
		"contacts": get_customer_contacts(cart_doc.customer),
	}
