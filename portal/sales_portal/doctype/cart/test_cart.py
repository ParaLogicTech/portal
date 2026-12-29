# Copyright (c) 2024, ParaLogic and Contributors
# See license.txt

from unittest.mock import patch

import frappe
from frappe.permissions import add_permission, update_permission_property
from frappe.realtime import can_subscribe_doc
from frappe.utils import add_days, getdate, nowdate

from portal.sales_portal.api.cart import (
	change_cart_customer,
	clear_cart,
	get_cart,
	place_order,
	reorder_items,
	update_cart_value,
	update_item_qty,
	update_item_value,
)
from portal.sales_portal.doctype.cart.cart import make_sales_order
from portal.tests.utils import (
	COMPANY,
	CURRENCY,
	CUSTOMER,
	CUSTOMER_USER,
	ITEM,
	ITEM_HIDDEN_FROM_CUSTOMERS,
	ITEM_IN_SUBGROUP,
	ITEM_NOT_IN_PORTAL,
	OTHER_CUSTOMER,
	OTHER_CUSTOMER_USER,
	PRICE_LIST,
	SALES_USER,
	PortalTestCase,
	get_user_contact,
	make_address,
	set_customer_price_list,
)

LOWER_PRICES = {
	"price_list_rate": 1,
	"rate": 1,
	"discount_percentage": 50,
	"margin_type": "Amount",
	"margin_rate_or_amount": -50,
	"is_free_item": 1,
}


class TestCart(PortalTestCase):
	def setUp(self):
		super().setUp()
		frappe.set_user(CUSTOMER_USER)

	def test_change_qty(self):
		cart = add_to_cart(qty=2)
		self.assertEqual(cart.is_customer_cart, 1)
		self.assertEqual(cart.grand_total, 200)

		updated_cart = add_to_cart(qty=5)
		self.assertEqual(updated_cart.name, cart.name)
		self.assertEqual(len(updated_cart["items"]), 1)
		self.assertEqual(updated_cart.grand_total, 500)

	def test_change_uom(self):
		frappe.set_user(SALES_USER)
		add_to_cart()
		row = add_to_cart(uom="_Test UOM 1")["items"][0]
		self.assertEqual((row.uom, row.conversion_factor, row.rate), ("_Test UOM 1", 10, 1000))

		self.assertRaisesRegex(frappe.ValidationError, "not allowed for Item", add_to_cart, uom="Nos")

	def test_customer_changes_uom(self):
		cart = add_to_cart()
		self.assertEqual(add_to_cart(uom="_Test UOM 1").grand_total, 1000)

		out = place_order(customer=CUSTOMER, cart_id=cart.name)
		self.assertEqual(frappe.db.get_value("Sales Order", out["sales_order"], "grand_total"), 1000)

	def test_taxes(self):
		def assert_tax(doc, rate, total):
			self.assertEqual(([d.rate for d in doc.taxes], doc.grand_total), ([rate], total))

		frappe.set_user("Administrator")
		make_vat_template("_Test Portal VAT", rate=5, is_default=1)
		frappe.set_user(CUSTOMER_USER)
		assert_tax(add_to_cart(), 5, 105)
		cart = add_to_cart(qty=2)
		assert_tax(cart, 5, 210)

		# Another customer or address changes the taxes
		frappe.set_user("Administrator")
		make_tax_category_rule("_Test Portal Customer Tax", rate=10)
		make_tax_category_rule("_Test Portal Address Tax", rate=20)
		other_customer = frappe.get_doc("Customer", OTHER_CUSTOMER)
		other_customer.tax_category = "_Test Portal Customer Tax"
		contact = frappe.get_doc({"doctype": "Contact", "first_name": "_Test Portal Contact"}).insert().name
		other_customer.append("portal_users", {"user": CUSTOMER_USER, "user_contact": contact})
		other_customer.save()

		frappe.set_user(CUSTOMER_USER)
		assert_tax(change_cart_customer(OTHER_CUSTOMER, cart.name)["doc"], 10, 220)

		frappe.set_user("Administrator")
		address = make_address(OTHER_CUSTOMER)
		frappe.db.set_value("Address", address, "tax_category", "_Test Portal Address Tax")
		frappe.set_user(CUSTOMER_USER)
		cart = update_cart_value("customer_address", address, cart_id=cart.name)["doc"]
		assert_tax(cart, 20, 240)

		out = place_order(customer=OTHER_CUSTOMER, cart_id=cart.name)
		sales_order = frappe.get_doc("Sales Order", out["sales_order"])
		self.assertEqual((sales_order.has_stin, sales_order.taxes_and_charges), (1, cart.taxes_and_charges))
		assert_tax(sales_order, 20, 240)

	def test_order_without_taxes(self):
		cart = add_to_cart()
		out = place_order(customer=CUSTOMER, cart_id=cart.name)
		sales_order = frappe.get_doc("Sales Order", out["sales_order"])
		self.assertEqual((sales_order.has_stin, sales_order.taxes, sales_order.grand_total), (0, [], 100))

	def test_disabled_item(self):
		cart = add_to_cart()
		add_to_cart(ITEM_IN_SUBGROUP)
		self.disable_item(ITEM)

		# The rest of the cart can still be changed
		self.assertEqual(add_to_cart(ITEM_IN_SUBGROUP, qty=2).grand_total, 300)

		for change in (
			lambda: add_to_cart(qty=2),
			lambda: add_to_cart(uom="_Test UOM 1"),
			lambda: place_order(customer=CUSTOMER, cart_id=cart.name),
		):
			self.assertRaisesRegex(frappe.ValidationError, "is disabled", change)

		self.assertEqual(add_to_cart(qty=0).grand_total, 200)

	def test_disabled_item_without_price(self):
		frappe.db.delete("Item Price", {"item_code": ITEM})
		self.assertEqual(add_to_cart()["items"][0].rate, 0)
		add_to_cart(ITEM_IN_SUBGROUP)
		self.disable_item(ITEM)

		self.assertEqual(add_to_cart(ITEM_IN_SUBGROUP, qty=2).grand_total, 200)

	def test_rate_of_disabled_item(self):
		frappe.set_user(SALES_USER)
		add_to_cart()
		self.disable_item(ITEM)
		self.assertRaisesRegex(frappe.ValidationError, "is disabled", change_rate, 80)

	def test_zero_qty_removes_item(self):
		add_to_cart(ITEM)
		add_to_cart(ITEM_IN_SUBGROUP)
		cart = add_to_cart(ITEM, qty=0)
		self.assertEqual([d.item_code for d in cart["items"]], [ITEM_IN_SUBGROUP])

	def test_clear_cart(self):
		frappe.set_user(SALES_USER)
		sales_user_cart = add_to_cart()

		frappe.set_user(CUSTOMER_USER)
		cart = add_to_cart()
		add_to_cart(ITEM_IN_SUBGROUP)
		cleared_cart = clear_cart(customer=CUSTOMER)["doc"]
		self.assertEqual((cleared_cart.name, cleared_cart["items"], cleared_cart.grand_total), (cart.name, [], 0))
		self.assertEqual(add_to_cart().name, cart.name)

		self.assertTrue(frappe.db.exists("Cart Item", {"parent": sales_user_cart.name}))

	def test_sales_user_has_separate_cart(self):
		customer_cart = add_to_cart()

		frappe.set_user(SALES_USER)
		sales_user_cart = add_to_cart()
		self.assertNotEqual(sales_user_cart.name, customer_cart.name)
		self.assertEqual(sales_user_cart.is_customer_cart, 0)

	def test_only_sales_user_can_change_rate(self):
		self.assertEqual(add_to_cart()["items"][0].rate, 100)
		self.assertEqual(change_rate(80).rate, 100)

		frappe.set_user(SALES_USER)
		add_to_cart()
		row = change_rate(80)
		self.assertEqual((row.rate, row.discount_percentage), (80, 20))

	def test_only_sales_user_can_set_discount(self):
		add_to_cart()
		self.assertEqual(change_item("discount_percentage", 20).rate, 100)

		frappe.set_user(SALES_USER)
		add_to_cart()
		row = change_item("discount_percentage", 20)
		self.assertEqual((row.discount_percentage, row.discount_amount, row.rate), (20, 20, 80))

		cart = add_to_cart(qty=2)
		self.assertEqual((cart["items"][0].rate, cart.grand_total), (80, 160))

		self.assertEqual(change_item("discount_percentage", 0).rate, 100)

	def test_price_fields(self):
		self.let_customers_save_carts()
		add_to_cart()
		self.assertEqual(self.change_price_fields().grand_total, 100)

		frappe.set_user(SALES_USER)
		add_to_cart()
		cart = self.change_price_fields()
		self.assertEqual((cart.items[0].rate, cart.additional_discount_percentage, cart.grand_total), (80, 50, 40))

	def test_prices_of_new_rows(self):
		self.let_customers_save_carts()
		cart = frappe.get_doc("Cart", add_to_cart().name)
		cart.append("items", {"item_code": ITEM_IN_SUBGROUP, "qty": 1, "uom": "_Test UOM", **LOWER_PRICES})
		cart.save()
		self.assertEqual([d.rate for d in cart.items], [100, 100])
		self.assertEqual([d.is_free_item for d in cart.items], [0, 0])

		frappe.db.set_value("Item Price", {"item_code": ITEM_IN_SUBGROUP}, "price_list_rate", 300)
		cart.items[0].item_code = ITEM_IN_SUBGROUP
		cart.save()
		self.assertEqual(cart.items[0].rate, 300)

	def test_prices_of_new_cart(self):
		self.let_customers_save_carts()
		set_customer_price_list(rate=90)
		for user, rate, total in ((CUSTOMER_USER, 90, 90), (SALES_USER, 80, 40)):
			frappe.set_user(user)
			cart = frappe.get_doc({
				"doctype": "Cart",
				"customer": CUSTOMER,
				"company": COMPANY,
				"currency": CURRENCY,
				"selling_price_list": PRICE_LIST,
				"additional_discount_percentage": 50,
				"items": [{"item_code": ITEM, "qty": 1, "uom": "_Test UOM", "price_list_rate": 100, "discount_percentage": 20}],
			}).insert()
			self.assertEqual((cart.items[0].rate, cart.grand_total), (rate, total))

	def test_discount_by_sales_user_is_kept(self):
		cart = add_to_cart()
		frappe.set_user(SALES_USER)
		cart = frappe.get_doc("Cart", cart.name)
		cart.additional_discount_percentage = 10
		cart.save()

		frappe.set_user(CUSTOMER_USER)
		self.assertEqual(add_to_cart(qty=2).grand_total, 180)

	def test_transaction_date(self):
		self.let_customers_save_carts()
		cart = frappe.get_doc("Cart", add_to_cart().name)
		cart.transaction_date = add_days(nowdate(), -30)
		cart.save()
		self.assertEqual(cart.transaction_date, getdate())

	def test_customer_price_list(self):
		set_customer_price_list(rate=80)
		self.assertEqual(add_to_cart()["items"][0].rate, 80)

	def test_customer_currency(self):
		frappe.db.set_value("Customer", CUSTOMER, "default_currency", "INR")
		with patch("erpnext.controllers.transaction_controller.get_exchange_rate", return_value=0.02):
			cart = add_to_cart()

		self.assertEqual((cart.currency, cart.conversion_rate), ("INR", 0.02))
		self.assertEqual((cart.grand_total, cart.base_grand_total), (5000, 100))

	def test_change_customer(self):
		set_customer_price_list(rate=80)
		cart = add_to_cart()

		frappe.set_user("Administrator")
		other_customer = frappe.get_doc("Customer", OTHER_CUSTOMER)
		contact = frappe.get_doc({"doctype": "Contact", "first_name": "_Test Portal Contact"}).insert().name
		other_customer.append("portal_users", {"user": CUSTOMER_USER, "user_contact": contact})
		other_customer.save()

		frappe.set_user(CUSTOMER_USER)
		cart = change_cart_customer(OTHER_CUSTOMER, cart.name)["doc"]
		self.assertEqual((cart.selling_price_list, cart["items"][0].rate), (PRICE_LIST, 100))
		self.assertEqual(cart.contact_person, contact)

	def test_cart_of_another_customer(self):
		cart = add_to_cart()
		self.assertRaises(frappe.PermissionError, change_cart_customer, OTHER_CUSTOMER, cart.name)

		frappe.set_user(OTHER_CUSTOMER_USER)
		self.assertRaises(frappe.PermissionError, get_cart, cart_id=cart.name)
		self.assertRaises(frappe.PermissionError, get_cart, customer=CUSTOMER)
		self.assertRaises(frappe.PermissionError, add_to_cart)
		self.assertRaises(frappe.PermissionError, place_order, cart_id=cart.name)

	def test_carts_only_through_portal(self):
		cart = frappe.get_doc("Cart", add_to_cart().name)
		cart.remarks = "Changed"
		self.assertRaises(frappe.PermissionError, cart.save)
		self.assertRaises(frappe.PermissionError, cart.submit)
		self.assertRaises(frappe.PermissionError, frappe.copy_doc(cart).insert)
		self.assertRaises(frappe.PermissionError, cart.check_permission, "read")
		self.assertRaises(frappe.PermissionError, frappe.get_list, "Cart")
		self.assertRaises(frappe.PermissionError, frappe.get_print, "Cart", cart.name)
		self.assertRaises(frappe.PermissionError, can_subscribe_doc, "Cart", cart.name)

	def test_cart_methods_for_another_customer(self):
		cart = add_to_cart().name
		frappe.set_user(OTHER_CUSTOMER_USER)
		own_cart = update_item_qty(ITEM, 1, customer=OTHER_CUSTOMER)["doc"].name

		for cart_args in ({"cart_id": cart}, {"customer": CUSTOMER}, {"customer": OTHER_CUSTOMER, "cart_id": cart}):
			for method, args in (
				(get_cart, ()),
				(update_item_qty, (ITEM, 5)),
				(update_item_value, (ITEM, "rate", 1)),
				(update_cart_value, ("remarks", "Changed")),
				(clear_cart, ()),
				(reorder_items, ("SO",)),
				(place_order, ()),
			):
				self.assertRaises(frappe.PermissionError, method, *args, **cart_args)
		self.assertRaises(frappe.PermissionError, change_cart_customer, OTHER_CUSTOMER, cart)
		self.assertRaises(frappe.PermissionError, change_cart_customer, CUSTOMER, own_cart)
		self.assertEqual(frappe.db.get_value("Cart", own_cart, "customer"), OTHER_CUSTOMER)

		doc = frappe.get_doc("Cart", cart)
		self.assertEqual((doc.docstatus, doc.customer, doc.remarks, doc.items[0].qty), (0, CUSTOMER, "", 1))

	def test_users_of_one_customer_have_separate_carts(self):
		cart = add_to_cart().name
		frappe.db.set_value("Customer Portal User", {"user": OTHER_CUSTOMER_USER}, "parent", CUSTOMER)

		frappe.set_user(OTHER_CUSTOMER_USER)
		self.assertRaises(frappe.PermissionError, get_cart, cart_id=cart)
		self.assertNotEqual(add_to_cart().name, cart)

	def test_user_without_access(self):
		cart = add_to_cart().name
		frappe.set_user("Administrator")
		frappe.get_doc("User", CUSTOMER_USER).remove_roles("Customer")

		frappe.set_user(CUSTOMER_USER)
		self.assertRaises(frappe.PermissionError, get_cart, cart_id=cart)
		self.assertRaises(frappe.PermissionError, add_to_cart)

		frappe.set_user("Guest")
		self.assertRaises(frappe.PermissionError, get_cart, cart_id=cart)

	def test_live_updates(self):
		def get_notified_users():
			with patch("frappe.publish_realtime") as publish:
				add_to_cart(qty=2)
			return [d.kwargs["user"] for d in publish.call_args_list if d.args[0] == "portal_doc_update"]

		self.assertEqual(set(get_notified_users()), {CUSTOMER_USER})
		frappe.set_user(SALES_USER)
		self.assertEqual(get_notified_users(), [])

	def test_address_and_contact(self):
		frappe.set_user("Administrator")
		address = make_address(CUSTOMER)
		other_address = make_address(OTHER_CUSTOMER)
		contact = get_user_contact(CUSTOMER_USER)
		other_contact = get_user_contact(OTHER_CUSTOMER_USER)
		frappe.db.set_value("Contact", other_contact, {
			"email_id": "other@example.com", "mobile_no": "0300", "phone": "0420",
		})
		frappe.clear_document_cache("Contact", other_contact)

		frappe.set_user(CUSTOMER_USER)
		add_to_cart()
		self.assertEqual(set_cart_value("customer_address", address).customer_address, address)
		self.assertEqual(set_cart_value("contact_person", contact).contact_person, contact)

		# Replaced by the customer's own, with its details
		contact_details = frappe.db.get_value("Contact", contact, ["email_id", "mobile_no", "phone"])
		for cart in (
			set_cart_value("customer_address", other_address),
			set_cart_value("contact_person", other_contact),
		):
			self.assertEqual((cart.customer_address, cart.contact_person), (address, contact))
			self.assertEqual(
				[cart.contact_email or None, cart.contact_mobile or None, cart.contact_phone or None],
				[d or None for d in contact_details],
			)
			self.assertNotIn(OTHER_CUSTOMER_USER, cart.contact_display)

	def test_address_and_contact_without_default(self):
		frappe.set_user("Administrator")
		other_address = make_address(OTHER_CUSTOMER)
		other_contact = get_user_contact(OTHER_CUSTOMER_USER)
		frappe.db.delete("Dynamic Link", {"link_doctype": "Customer", "link_name": CUSTOMER})
		self.set_user_contact(None)

		frappe.set_user(CUSTOMER_USER)
		add_to_cart()
		set_cart_value("customer_address", other_address)
		cart = set_cart_value("contact_person", other_contact)
		for fieldname in (
			"customer_address", "address_display", "contact_person", "contact_display", "contact_email",
			"contact_mobile", "contact_phone",
		):
			self.assertFalse(cart.get(fieldname), fieldname)

	def test_shipping_and_company_address(self):
		self.let_customers_save_carts()
		frappe.set_user("Administrator")
		address = make_address(CUSTOMER)
		other_address = make_address(OTHER_CUSTOMER)

		frappe.set_user(CUSTOMER_USER)
		cart = frappe.get_doc("Cart", add_to_cart().name)
		company_address = cart.company_address
		cart.update({"shipping_address_name": other_address, "company_address": other_address})
		cart.save()
		self.assertEqual((cart.shipping_address_name, cart.company_address), (address, company_address))
		self.assertNotIn(OTHER_CUSTOMER, cart.shipping_address)

	def test_primary_contact_without_link(self):
		contact = self.set_primary_contact(OTHER_CUSTOMER_USER)
		self.set_user_contact(None)
		for qty in (1, 2, 3):
			self.assertEqual(add_to_cart(qty=qty).contact_person, contact)

	def test_contact_of_portal_user(self):
		primary_contact = self.set_primary_contact(OTHER_CUSTOMER_USER)
		contact = get_user_contact(CUSTOMER_USER)
		email = frappe.db.get_value("Contact", contact, "email_id")
		self.assertTrue(email)

		self.assertEqual(get_cart(customer=CUSTOMER)["doc"].contact_person, contact)
		cart = add_to_cart()
		self.assertEqual((cart.contact_person, cart.contact_email), (contact, email))

		out = place_order(customer=CUSTOMER, cart_id=cart.name)
		order_contact = frappe.db.get_value("Sales Order", out["sales_order"], ["contact_person", "contact_email"])
		self.assertEqual(order_contact, (contact, email))
		self.assertEqual(out["doc"].contact_person, contact)

		frappe.set_user(SALES_USER)
		self.assertEqual(add_to_cart().contact_person, primary_contact)

	def test_chosen_contact_is_kept(self):
		self.set_primary_contact(OTHER_CUSTOMER_USER)
		frappe.set_user("Administrator")
		chosen_contact = frappe.get_doc({
			"doctype": "Contact",
			"first_name": "_Test Portal Contact",
			"links": [{"link_doctype": "Customer", "link_name": CUSTOMER}],
		}).insert().name

		frappe.set_user(CUSTOMER_USER)
		add_to_cart()
		set_cart_value("contact_person", chosen_contact)
		self.assertEqual(add_to_cart(qty=2).contact_person, chosen_contact)

		self.assertEqual(set_cart_value("contact_person", None).contact_person, get_user_contact(CUSTOMER_USER))

	def test_unlinked_contact_of_portal_user(self):
		primary_contact = self.set_primary_contact(CUSTOMER_USER)
		self.set_user_contact(get_user_contact(OTHER_CUSTOMER_USER))
		self.assertEqual(add_to_cart().contact_person, primary_contact)

	def test_place_order(self):
		cart = add_to_cart(qty=2)
		out = place_order(customer=CUSTOMER, cart_id=cart.name)
		self.assertEqual(out["doc"]["items"], [])
		self.assertEqual(frappe.db.get_value("Cart", cart.name, ["docstatus", "status"]), (1, "To Receive"))

		sales_order = frappe.get_doc("Sales Order", out["sales_order"])
		self.assertEqual((sales_order.docstatus, sales_order.customer, sales_order.cart), (0, CUSTOMER, cart.name))
		self.assertEqual((sales_order.items[0].item_code, sales_order.grand_total), (ITEM, 200))

		self.assertRaises(frappe.DoesNotExistError, place_order, customer=CUSTOMER, cart_id=cart.name)

		frappe.set_user("Administrator")
		sales_order.delivery_date = add_days(nowdate(), 10)
		sales_order.submit()
		self.assertEqual(frappe.db.get_value("Cart", cart.name, "status"), "Ordered")

	def test_place_order_keeps_delivery_date(self):
		delivery_date = add_days(getdate(), 10)
		cart = add_to_cart()
		set_cart_value("delivery_date", delivery_date)
		out = place_order(customer=CUSTOMER, cart_id=cart.name)

		sales_order = frappe.get_doc("Sales Order", out["sales_order"])
		self.assertEqual(sales_order.delivery_date, delivery_date)
		self.assertEqual(sales_order.items[0].delivery_date, delivery_date)

	def test_delivery_date_can_be_cleared(self):
		cart = add_to_cart()
		set_cart_value("delivery_date", add_days(getdate(), 10))
		self.assertIsNone(set_cart_value("delivery_date", "").delivery_date)
		out = place_order(customer=CUSTOMER, cart_id=cart.name)
		self.assertIsNone(frappe.db.get_value("Sales Order", out["sales_order"], "delivery_date"))

	def test_make_sales_order_from_submitted_cart(self):
		frappe.set_user(SALES_USER)
		cart = frappe.get_doc("Cart", add_to_cart(qty=2).name)
		self.assertRaises(frappe.ValidationError, make_sales_order, cart.name)

		cart.order_confirmed = 1
		cart.submit()
		cart.run_method("onload")
		self.assertFalse(cart.get_onload("has_active_sales_order"))

		sales_order = make_sales_order(cart.name)
		self.assertTrue(sales_order.is_new())
		self.assertEqual((sales_order.customer, sales_order.cart), (CUSTOMER, cart.name))
		self.assertEqual((sales_order.items[0].item_code, sales_order.grand_total), (ITEM, 200))

		sales_order.delivery_date = add_days(nowdate(), 10)
		sales_order.save()
		self.assertEqual(frappe.db.get_value("Cart", cart.name, "status"), "To Receive")

		sales_order.submit()
		self.assertEqual(frappe.db.get_value("Cart", cart.name, "status"), "Ordered")

	def test_make_sales_order_only_without_an_active_one(self):
		cart = add_to_cart()
		out = place_order(customer=CUSTOMER, cart_id=cart.name)

		frappe.set_user("Administrator")
		cart = frappe.get_doc("Cart", cart.name)
		cart.run_method("onload")
		self.assertTrue(cart.get_onload("has_active_sales_order"))
		self.assertRaisesRegex(frappe.ValidationError, "already exists", make_sales_order, cart.name)

		sales_order = frappe.get_doc("Sales Order", out["sales_order"])
		sales_order.delivery_date = add_days(nowdate(), 10)
		sales_order.submit()
		self.assertRaisesRegex(frappe.ValidationError, "already exists", make_sales_order, cart.name)

		sales_order.cancel()
		self.assertEqual(make_sales_order(cart.name).cart, cart.name)

	def test_customer_cannot_make_sales_order(self):
		frappe.set_user(CUSTOMER_USER)
		cart = add_to_cart()
		place_order(customer=CUSTOMER, cart_id=cart.name)
		self.assertRaises(frappe.PermissionError, make_sales_order, cart.name)

	def test_cannot_place_empty_order(self):
		cart = add_to_cart(qty=0)
		self.assertRaisesRegex(
			frappe.ValidationError, "Cart is empty", place_order, customer=CUSTOMER, cart_id=cart.name,
		)

	def test_hidden_prices_are_still_ordered(self):
		frappe.db.set_value("Customer", CUSTOMER, "hide_item_prices_from_customer_portal", 1)
		cart = add_to_cart(qty=2)
		self.assertFalse(cart.grand_total)
		self.assertFalse(cart["items"][0].rate)

		out = place_order(customer=CUSTOMER, cart_id=cart.name)
		self.assertEqual(frappe.db.get_value("Sales Order", out["sales_order"], "grand_total"), 200)

	def test_reorder_items(self):
		cart = add_to_cart(ITEM, qty=2)
		sales_order = place_order(customer=CUSTOMER, cart_id=cart.name)["sales_order"]

		add_to_cart(ITEM_IN_SUBGROUP)
		out = reorder_items(sales_order, customer=CUSTOMER)
		self.assertEqual(out["no_of_items_added"], 1)
		self.assertCountEqual([(d.item_code, d.qty) for d in out["doc"]["items"]], [(ITEM_IN_SUBGROUP, 1), (ITEM, 2)])

		# Items already in the cart keep their qty
		out = reorder_items(sales_order, customer=CUSTOMER)
		self.assertEqual((out["no_of_items_added"], out["unavailable_items"]), (0, []))

		frappe.set_user(OTHER_CUSTOMER_USER)
		self.assertRaises(frappe.PermissionError, reorder_items, sales_order, customer=OTHER_CUSTOMER)

	def test_reorder_unavailable_items(self):
		cart = add_to_cart(ITEM)
		add_to_cart(ITEM_IN_SUBGROUP)
		sales_order = place_order(customer=CUSTOMER, cart_id=cart.name)["sales_order"]

		def reorder(user):
			frappe.set_user(user)
			clear_cart(customer=CUSTOMER)
			out = reorder_items(sales_order, customer=CUSTOMER)
			return [d.item_code for d in out["doc"]["items"]], out["no_of_items_added"], out["unavailable_items"]

		frappe.db.set_value("Item", ITEM, "show_in_sales_portal", 0)
		frappe.clear_document_cache("Item", ITEM)
		self.addCleanup(frappe.clear_document_cache, "Item", ITEM)
		self.assertEqual(reorder(CUSTOMER_USER), ([ITEM_IN_SUBGROUP], 1, [ITEM]))
		self.assertCountEqual(reorder(SALES_USER)[0], [ITEM, ITEM_IN_SUBGROUP])

		self.disable_item(ITEM_IN_SUBGROUP)
		self.assertEqual(reorder(CUSTOMER_USER), ([], 0, [ITEM, ITEM_IN_SUBGROUP]))
		self.assertEqual(reorder(SALES_USER), ([ITEM], 1, [ITEM_IN_SUBGROUP]))

	def let_customers_save_carts(self):
		user = frappe.session.user
		frappe.set_user("Administrator")
		self.addCleanup(frappe.clear_cache, doctype="Cart")
		add_permission("Cart", "Customer")
		for ptype in ("create", "write"):
			update_permission_property("Cart", "Customer", 0, ptype, 1)
		frappe.set_user(user)

	def test_items_not_in_portal(self):
		for item_code in (ITEM_HIDDEN_FROM_CUSTOMERS, ITEM_NOT_IN_PORTAL):
			self.assertRaisesRegex(frappe.PermissionError, "is not available", add_to_cart, item_code)
			self.assertRaisesRegex(
				frappe.PermissionError, "is not available", update_item_value, item_code, "rate", 1, customer=CUSTOMER,
			)

		frappe.set_user(SALES_USER)
		self.assertEqual(add_to_cart(ITEM_HIDDEN_FROM_CUSTOMERS)["items"][0].rate, 100)

	def test_hidden_item_added_by_sales_user(self):
		cart = add_to_cart().name
		frappe.set_user(SALES_USER)
		update_item_qty(ITEM_HIDDEN_FROM_CUSTOMERS, 1, cart_id=cart)

		frappe.set_user(CUSTOMER_USER)
		self.assertEqual(add_to_cart(qty=2).grand_total, 300)
		sales_order = place_order(customer=CUSTOMER, cart_id=cart)["sales_order"]
		self.assertEqual(frappe.db.get_value("Sales Order", sales_order, "grand_total"), 300)

		out = reorder_items(sales_order, customer=CUSTOMER)
		self.assertEqual(out["no_of_items_added"], 1)
		self.assertEqual([d.item_code for d in out["doc"]["items"]], [ITEM])

	def change_price_fields(self):
		cart = frappe.get_doc("Cart", get_cart(customer=CUSTOMER)["doc"].name)
		cart.update({"additional_discount_percentage": 50, "apply_discount_on": "Net Total"})
		cart.items[0].discount_percentage = 20
		cart.save()
		return cart

	def set_primary_contact(self, user):
		contact = get_user_contact(user)
		frappe.db.set_value("Customer", CUSTOMER, "customer_primary_contact", contact)
		frappe.clear_document_cache("Customer", CUSTOMER)
		return contact

	def set_user_contact(self, contact):
		frappe.db.set_value("Customer Portal User", {"parent": CUSTOMER, "user": CUSTOMER_USER}, "user_contact", contact)
		frappe.clear_document_cache("Customer", CUSTOMER)

	def disable_item(self, item_code):
		frappe.db.set_value("Item", item_code, "disabled", 1)
		frappe.clear_document_cache("Item", item_code)
		self.addCleanup(frappe.clear_document_cache, "Item", item_code)


def make_vat_template(title, rate, is_default=0):
	return frappe.get_doc({
		"doctype": "Sales Taxes and Charges Template",
		"title": title,
		"company": COMPANY,
		"is_default": is_default,
		"taxes": [{
			"charge_type": "On Net Total",
			"account_head": frappe.db.get_value("Account", {"company": COMPANY, "account_type": "Tax", "is_group": 0}),
			"description": "VAT",
			"rate": rate,
		}],
	}).insert().name


def make_tax_category_rule(tax_category, rate):
	frappe.get_doc({"doctype": "Tax Category", "title": tax_category}).insert()
	frappe.get_doc({
		"doctype": "Tax Rule",
		"tax_type": "Sales",
		"company": COMPANY,
		"tax_category": tax_category,
		"sales_tax_template": make_vat_template(tax_category, rate),
	}).insert()


def add_to_cart(item_code=ITEM, qty=1, uom=None):
	return update_item_qty(item_code, qty, uom=uom, customer=CUSTOMER)["doc"]


def change_rate(rate):
	return change_item("rate", rate)


def change_item(fieldname, value):
	return update_item_value(ITEM, fieldname, value, customer=CUSTOMER)["doc"]["items"][0]


def set_cart_value(fieldname, value):
	return update_cart_value(fieldname, value, customer=CUSTOMER)["doc"]
