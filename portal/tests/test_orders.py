from unittest.mock import patch

import frappe
from erpnext.selling.doctype.sales_order.test_sales_order import make_sales_order

from portal.sales_portal.api.orders import get_sales_order, get_sales_order_list, send_sales_order_email
from portal.tests.utils import (
	COMPANY,
	CURRENCY,
	CUSTOMER,
	CUSTOMER_USER,
	ITEM,
	OTHER_CUSTOMER,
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

	def test_hidden_prices(self):
		frappe.db.set_value("Customer", CUSTOMER, "hide_item_prices_from_customer_portal", 1)

		frappe.set_user(CUSTOMER_USER)
		self.assertIsNone(get_sales_order_list(fields=["name", "grand_total"])[0].grand_total)
		order = get_sales_order(self.order).doc
		self.assertFalse(order.grand_total)
		self.assertFalse(order["items"][0].rate)

		frappe.set_user(SALES_USER)
		self.assertEqual(get_sales_order(self.order).doc.grand_total, 1000)

	def test_customer_cannot_choose_email_recipient(self):
		frappe.set_user(CUSTOMER_USER)
		self.assertEqual(self.get_email_recipients("someone@example.com"), [CUSTOMER_USER])

		frappe.set_user(SALES_USER)
		self.assertEqual(self.get_email_recipients("someone@example.com"), ["someone@example.com"])

	def get_email_recipients(self, recipient):
		with patch("frappe.core.doctype.communication.email._make") as make_email:
			send_sales_order_email(self.order, recipient=recipient, subject="Order", message="Your order")

		return make_email.call_args.kwargs["recipients"]


def make_draft_order(customer):
	return make_sales_order(
		customer=customer,
		company=COMPANY,
		currency=CURRENCY,
		item_code=ITEM,
		warehouse=WAREHOUSE,
		do_not_submit=True,
	).name
