from unittest.mock import patch

import frappe
import frappe.client
from erpnext.selling.doctype.sales_order.test_sales_order import make_sales_order
from frappe.realtime import can_subscribe_doc
from frappe.utils.print_format import download_pdf

from portal.sales_portal.api.orders import (
	get_sales_order,
	get_sales_order_email_template,
	get_sales_order_list,
	send_sales_order_email,
)
from portal.tests.utils import (
	COMPANY,
	CURRENCY,
	CUSTOMER,
	CUSTOMER_USER,
	ITEM,
	OTHER_CUSTOMER,
	OTHER_CUSTOMER_USER,
	SALES_USER,
	WAREHOUSE,
	PortalTestCase,
)


class TestOrders(PortalTestCase):
	def setUp(self):
		super().setUp()
		self.order = make_draft_order(CUSTOMER)
		self.other_order = make_draft_order(OTHER_CUSTOMER)

	def test_customer_sees_own_orders(self):
		frappe.set_user(CUSTOMER_USER)
		self.assertEqual([d.name for d in get_sales_order_list()], [self.order])
		self.assertEqual(get_sales_order(self.order).doc.name, self.order)
		self.assertRaises(frappe.PermissionError, get_sales_order, self.other_order)

	def test_orders_only_through_portal(self):
		frappe.set_user(CUSTOMER_USER)
		for name in (self.order, self.other_order):
			self.assertFalse(frappe.has_permission("Sales Order", doc=name))
			self.assertRaises(frappe.PermissionError, frappe.client.get, "Sales Order", name)
			self.assertRaises(frappe.PermissionError, can_subscribe_doc, "Sales Order", name)
		self.assertRaises(frappe.PermissionError, frappe.get_list, "Sales Order")

	@patch("frappe.utils.jinja_globals.bundled_asset", new=lambda path, *args: path)
	def test_order_of_another_customer(self):
		frappe.db.set_single_value("Print Settings", "allow_print_for_draft", 1)
		frappe.set_user(CUSTOMER_USER)
		for method in (get_sales_order, get_sales_order_email_template, send_sales_order_email):
			self.assertRaises(frappe.PermissionError, method, self.other_order)
		for method in (frappe.get_print, download_pdf):
			self.assertRaises(frappe.PermissionError, method, "Sales Order", self.other_order)

		for filters in (
			{"customer": OTHER_CUSTOMER},
			{"name": self.other_order},
			[["Sales Order", "customer", "=", OTHER_CUSTOMER]],
			[["Sales Order Item", "parent", "=", self.other_order]],
		):
			self.assertEqual(get_sales_order_list(filters=filters), [])

	def test_order_list_conditions(self):
		frappe.set_user(CUSTOMER_USER)
		orders = get_sales_order_list(
			filters=[["Sales Order", "docstatus", "<", 2], ["Sales Order Item", "item_code", "=", ITEM]],
			order_by="transaction_date desc, name desc",
			group_by="name",
		)
		self.assertEqual([d.name for d in orders], [self.order])
		self.assertNotIn("ignore_pricing_rule", get_sales_order_list(fields=["name", "ignore_pricing_rule"])[0])

		for conditions in (
			{"filters": [["User", "name", "like", "%"]]},
			{"filters": {"ignore_pricing_rule": 1}},
			{"order_by": "`tabUser`.`name`"},
			{"order_by": "ignore_pricing_rule"},
			{"order_by": "(select 1)"},
			{"group_by": "sleep(1)"},
		):
			self.assertRaises(frappe.PermissionError, get_sales_order_list, **conditions)

	def test_order_with_two_matching_rows(self):
		order = frappe.get_doc("Sales Order", self.order)
		order.append("items", frappe.copy_doc(order.items[0]).as_dict())
		order.save()

		frappe.set_user(CUSTOMER_USER)
		filters = [["Sales Order Item", "item_code", "=", ITEM]]
		self.assertEqual([d.name for d in get_sales_order_list(filters=filters, group_by="name")], [self.order])

	def test_order_list_sorting(self):
		orders = [self.order, make_draft_order(CUSTOMER)]

		frappe.set_user(CUSTOMER_USER)
		self.assertEqual([d.name for d in get_sales_order_list(order_by="name asc")], orders)
		self.assertEqual([d.name for d in get_sales_order_list(order_by="transaction_date desc, name desc")], orders[::-1])

	def test_user_without_access(self):
		frappe.get_doc("User", CUSTOMER_USER).remove_roles("Customer")
		frappe.db.set_value("Customer", OTHER_CUSTOMER, "disabled", 1)
		frappe.clear_document_cache("Customer", OTHER_CUSTOMER)

		for user, order in ((CUSTOMER_USER, self.order), (OTHER_CUSTOMER_USER, self.other_order), ("Guest", self.order)):
			frappe.set_user(user)
			self.assertRaises(frappe.PermissionError, get_sales_order, order)
			self.assertRaises(frappe.PermissionError, frappe.get_print, "Sales Order", order)

		frappe.set_user(CUSTOMER_USER)
		self.assertRaises(frappe.PermissionError, get_sales_order_list)
		frappe.set_user(OTHER_CUSTOMER_USER)
		self.assertEqual(get_sales_order_list(), [])

	def test_live_updates(self):
		order = frappe.get_doc("Sales Order", self.order)
		with patch("frappe.publish_realtime") as publish:
			order.save()

		users = [d.kwargs["user"] for d in publish.call_args_list if d.args[0] == "portal_doc_update"]
		self.assertEqual(users, [CUSTOMER_USER])

	def test_hidden_prices(self):
		frappe.db.set_value("Customer", CUSTOMER, "hide_item_prices_from_customer_portal", 1)

		frappe.set_user(CUSTOMER_USER)
		self.assertIsNone(get_sales_order_list(fields=["name", "grand_total"])[0].grand_total)
		order = get_sales_order(self.order).doc
		self.assertFalse(order.grand_total)
		self.assertFalse(order["items"][0].rate)

		frappe.set_user(SALES_USER)
		self.assertEqual(get_sales_order(self.order).doc.grand_total, 1000)

	def test_hidden_prices_in_lists(self):
		fields = ["name", "grand_total as total", "items.rate as rate", "in_words"]
		price_conditions = (
			{"filters": {"grand_total": [">", 1]}},
			{"filters": [["Sales Order Item", "rate", ">", 1]]},
			{"order_by": "grand_total desc"},
			{"group_by": "`tabSales Order`.`grand_total`"},
		)

		frappe.set_user(CUSTOMER_USER)
		self.assertNotIn("total", get_sales_order_list(fields=fields)[0])
		for conditions in price_conditions:
			self.assertEqual(len(get_sales_order_list(**conditions)), 1)

		frappe.db.set_value("Customer", CUSTOMER, "hide_item_prices_from_customer_portal", 1)
		frappe.clear_document_cache("Customer", CUSTOMER)
		order = get_sales_order_list(fields=frappe.as_json(fields), filters=[["Sales Order", "docstatus", "<", 2]])[0]
		self.assertIsNone(order.in_words)
		self.assertFalse({"total", "rate"} & set(order))
		for conditions in price_conditions:
			self.assertRaises(frappe.PermissionError, get_sales_order_list, **conditions)

		frappe.set_user(SALES_USER)
		order = get_sales_order_list(fields=fields, filters={"name": self.order, "grand_total": 1000})[0]
		self.assertEqual((order.total, order.rate), (1000, 100))

	# CI has no built assets
	@patch("frappe.utils.jinja_globals.bundled_asset", new=lambda path, *args: path)
	def test_hidden_prices_in_print(self):
		frappe.db.set_single_value("Print Settings", "allow_print_for_draft", 1)
		frappe.set_user(CUSTOMER_USER)
		self.assertIn("1,000", frappe.get_print("Sales Order", self.order))
		self.assertIsNone(self.send_email()["print_html"])

		frappe.db.set_value("Customer", CUSTOMER, "hide_item_prices_from_customer_portal", 1)
		frappe.clear_document_cache("Customer", CUSTOMER)
		for html in (frappe.get_print("Sales Order", self.order), self.send_email()["print_html"]):
			self.assertIn(ITEM, html)
			self.assertNotIn("1,000", html)
			self.assertNotIn("Thousand", html)

		order = frappe.get_doc("Sales Order", self.order)
		order.run_method("before_print")
		self.assertTrue(order.hide_prices_in_print)

		frappe.set_user(SALES_USER)
		self.assertIn("1,000", frappe.get_print("Sales Order", self.order))
		order = frappe.get_doc("Sales Order", self.order)
		order.run_method("before_print")
		self.assertFalse(order.get("hide_prices_in_print"))
		self.assertIsNone(self.send_email(recipient=SALES_USER)["print_html"])

	def test_email_recipients(self):
		frappe.db.set_value("Sales Order", self.order, "contact_email", "contact@example.com")

		frappe.set_user(CUSTOMER_USER)
		email = self.send_email(recipient=CUSTOMER_USER, cc="contact@example.com")
		self.assertEqual((email["recipients"], email["cc"]), ([CUSTOMER_USER], ["contact@example.com"]))
		email = self.send_email(recipient="someone@example.com", cc="someone@example.com")
		self.assertEqual((email["recipients"], email["cc"]), (["contact@example.com"], None))
		email = self.send_email(recipient=CUSTOMER_USER, cc="contact@example.com, someone@example.com")
		self.assertIsNone(email["cc"])

		frappe.set_user(SALES_USER)
		email = self.send_email(recipient="someone@example.com", cc="someone.else@example.com")
		self.assertEqual((email["recipients"], email["cc"]), (["someone@example.com"], ["someone.else@example.com"]))

	def test_email_template(self):
		template = frappe.get_doc({
			"doctype": "Email Template",
			"name": "_Test Portal Order",
			"subject": "Order {{ name }}",
			"response": "Thank you",
		}).insert()
		frappe.db.set_single_value("Sales Portal Settings", "sales_order_email_template", template.name)

		frappe.set_user(CUSTOMER_USER)
		email = self.send_email(subject="My subject", message="My message")
		self.assertEqual(email["subject"], f"Order {self.order}")
		self.assertIn("Thank you", email["content"])

		frappe.set_user(SALES_USER)
		email = self.send_email(recipient=SALES_USER, subject="My subject", message="My message")
		self.assertEqual((email["subject"], email["content"]), ("My subject", "My message"))

	def send_email(self, subject="Order", message="Your order", **kwargs):
		with patch("frappe.core.doctype.communication.email._make") as make_email:
			send_sales_order_email(self.order, subject=subject, message=message, **kwargs)

		return make_email.call_args.kwargs


def make_draft_order(customer):
	return make_sales_order(
		customer=customer,
		company=COMPANY,
		currency=CURRENCY,
		item_code=ITEM,
		warehouse=WAREHOUSE,
		do_not_submit=True,
	).name
