# Copyright (c) 2024, ParaLogic and Contributors
# See license.txt

import frappe

from portal.permissions import are_item_prices_hidden
from portal.sales_portal.api.items import get_item_prices
from portal.sales_portal.api.settings import get_settings
from portal.tests.utils import (
	COMPANY,
	CUSTOMER,
	CUSTOMER_USER,
	ITEM,
	ITEM_HIDDEN_FROM_CUSTOMERS,
	OTHER_CUSTOMER,
	PRICE_LIST,
	SALES_USER,
	PortalTestCase,
	get_user_contact,
	set_customer_price_list,
)


class TestSalesPortalSettings(PortalTestCase):
	def test_get_settings(self):
		self.addCleanup(frappe.clear_document_cache, "Sales Portal Settings", "Sales Portal Settings")
		frappe.db.set_single_value("Sales Portal Settings", "show_stock_availability", "Hide Stock Availability")
		set_show_item_prices("Hide Item Prices")
		frappe.db.set_value("User", CUSTOMER_USER, "time_zone", "Asia/Karachi")

		for user, is_system_user in ((CUSTOMER_USER, False), (SALES_USER, True)):
			frappe.set_user(user)
			settings = get_settings()
			self.assertEqual(settings.is_system_user, is_system_user)
			self.assertEqual(settings.company, COMPANY)
			self.assertEqual(settings.show_stock_availability, "Hide Stock Availability")
			self.assertEqual(settings.show_item_prices, "Hide Item Prices")
			self.assertEqual(settings.user_full_name, frappe.db.get_value("User", user, "full_name"))

		frappe.set_user(CUSTOMER_USER)
		self.assertEqual(get_settings().user_timezone, "Asia/Karachi")

	def test_show_item_prices(self):
		frappe.set_user(SALES_USER)

		set_show_item_prices("Hide Item Prices")
		self.assertTrue(are_item_prices_hidden(CUSTOMER))

		set_show_item_prices("Show Prices only for Customers")
		self.assertTrue(are_item_prices_hidden())
		self.assertFalse(are_item_prices_hidden(CUSTOMER))

		set_show_item_prices("Show Prices to Everyone")
		self.assertFalse(are_item_prices_hidden())

	def test_prices_hidden_from_one_customer(self):
		set_show_item_prices("Show Prices to Everyone")
		frappe.db.set_value("Customer", CUSTOMER, "hide_item_prices_from_customer_portal", 1)

		frappe.set_user(CUSTOMER_USER)
		self.assertTrue(are_item_prices_hidden(CUSTOMER))

		frappe.set_user(SALES_USER)
		self.assertFalse(are_item_prices_hidden(CUSTOMER))

	def test_get_item_prices(self):
		frappe.set_user(CUSTOMER_USER)
		out = get_item_prices(CUSTOMER)
		self.assertEqual(out.price_list, PRICE_LIST)
		self.assertEqual(out.item_prices_map[ITEM]["price_list_rate"], 100)
		self.assertNotIn(ITEM_HIDDEN_FROM_CUSTOMERS, out.item_prices_map)
		self.assertRaises(frappe.PermissionError, get_item_prices, OTHER_CUSTOMER)

		set_show_item_prices("Hide Item Prices")
		self.assertEqual(get_item_prices(CUSTOMER).item_prices_map, {})

	def test_standard_prices(self):
		frappe.set_user(CUSTOMER_USER)
		self.assertEqual(get_item_prices().item_prices_map, {})

		frappe.set_user(SALES_USER)
		self.assertEqual(get_item_prices().item_prices_map[ITEM]["price_list_rate"], 100)

	def test_user_without_customers(self):
		customer = frappe.get_doc("Customer", CUSTOMER)
		customer.portal_users = []
		customer.save()

		frappe.set_user(CUSTOMER_USER)
		set_show_item_prices("Show Prices to Everyone")
		self.assertEqual(get_item_prices().item_prices_map[ITEM]["price_list_rate"], 100)

		set_show_item_prices("Show Prices only for Customers")
		self.assertEqual(get_item_prices().item_prices_map, {})

	def test_user_with_two_customers(self):
		set_customer_price_list(rate=80)
		customer = frappe.get_doc("Customer", OTHER_CUSTOMER)
		customer.append("portal_users", {"user": CUSTOMER_USER, "user_contact": get_user_contact(CUSTOMER_USER)})
		customer.save()

		frappe.set_user(CUSTOMER_USER)
		self.assertEqual(get_item_prices().item_prices_map, {})
		self.assertEqual(get_item_prices(CUSTOMER).item_prices_map[ITEM]["price_list_rate"], 80)
		self.assertEqual(get_item_prices(OTHER_CUSTOMER).item_prices_map[ITEM]["price_list_rate"], 100)

	def test_customer_price_list(self):
		set_customer_price_list(rate=80)

		frappe.set_user(CUSTOMER_USER)
		self.assertEqual(get_item_prices(CUSTOMER).item_prices_map[ITEM]["price_list_rate"], 80)


def set_show_item_prices(value):
	frappe.db.set_single_value("Sales Portal Settings", "show_item_prices", value)
