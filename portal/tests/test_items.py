from unittest.mock import patch

import frappe
from erpnext.stock.utils import get_bin

from portal.sales_portal.api.items import get_item_stock_data
from portal.tests.utils import (
	CUSTOMER,
	CUSTOMER_USER,
	ITEM,
	ITEM_IN_SUBGROUP,
	ITEMS,
	SALES_USER,
	WAREHOUSE,
	PortalTestCase,
)

OTHER_WAREHOUSE = "_Test Warehouse - _TC"


class TestItemStock(PortalTestCase):
	def setUp(self):
		super().setUp()
		set_stock_settings("Show Availability with Qty", based_on="Stock Qty")

	def test_available_qty(self):
		set_stock(ITEM, actual_qty=5, projected_qty=-2)
		set_stock(ITEM, actual_qty=3, projected_qty=1, warehouse=OTHER_WAREHOUSE)

		for user in (CUSTOMER_USER, SALES_USER):
			frappe.set_user(user)
			self.assertEqual(get_stock(ITEM), {"is_available": True, "available_qty": 8, "uom": "_Test UOM"})

	def test_projected_qty(self):
		set_stock(ITEM, actual_qty=5, projected_qty=-2)
		set_stock_settings("Show Availability with Qty", based_on="Projected Qty")

		frappe.set_user(CUSTOMER_USER)
		self.assertEqual(get_stock(ITEM), {"is_available": False, "available_qty": -2, "uom": "_Test UOM"})

	def test_available_to_promise(self):
		set_stock_settings("Show Availability with Qty", based_on="Available Qty")
		set_stock(
			ITEM,
			actual_qty=50,
			projected_qty=100,
			reserved_qty=20,
			packed_qty=5,
			packed_qty_for_customers=4,
			reserved_qty_for_production=3,
			reserved_qty_for_sub_contract=2,
		)
		self.assert_available_qty(21)

		# A shortage in one warehouse counts against the others
		set_stock(ITEM, actual_qty=1, reserved_qty=12, warehouse=OTHER_WAREHOUSE)
		self.assert_available_qty(10)

		# Reservations that the orders' own Work Orders will produce don't count
		covered_qty = {(ITEM, WAREHOUSE): {"SO-1": 5, "SO-2": 1}, (ITEM, OTHER_WAREHOUSE): {"SO-1": 2}}
		with patch(
			"erpnext.stock.stock_availability.get_reservations_covered_by_production", return_value=covered_qty,
		):
			self.assert_available_qty(18)

	def test_all_stock_reserved(self):
		set_stock(ITEM, actual_qty=5, projected_qty=10, reserved_qty=8)
		set_stock_settings("Show Availability with Qty", based_on="Available Qty")
		self.assert_available_qty(-3)

		set_stock_settings("Show Availability without Qty", based_on="Available Qty")
		self.assertEqual(get_stock(ITEM), {"is_available": False})

	def test_qty_in_sales_uom(self):
		set_stock(ITEM, actual_qty=25)
		frappe.db.set_value("Item", ITEM, "sales_uom", "_Test UOM 1")

		frappe.set_user(CUSTOMER_USER)
		self.assertEqual(get_stock(ITEM), {"is_available": True, "available_qty": 2.5, "uom": "_Test UOM 1"})

	def test_availability_without_qty(self):
		set_stock(ITEM, actual_qty=5, projected_qty=-2)
		set_stock(ITEM_IN_SUBGROUP, actual_qty=-1, projected_qty=4)

		for based_on, available_item, unavailable_item in (
			("Stock Qty", ITEM, ITEM_IN_SUBGROUP),
			("Projected Qty", ITEM_IN_SUBGROUP, ITEM),
		):
			set_stock_settings("Show Availability without Qty", based_on=based_on)
			for user in (CUSTOMER_USER, SALES_USER):
				frappe.set_user(user)
				self.assertEqual(get_stock(available_item), {"is_available": True})
				self.assertEqual(get_stock(unavailable_item), {"is_available": False})

	def test_hidden_availability(self):
		set_stock(ITEM, actual_qty=5)
		set_stock_settings("Hide Stock Availability")

		for user in (CUSTOMER_USER, SALES_USER):
			frappe.set_user(user)
			self.assertEqual(get_item_stock_data(), {})

	def test_items_with_stock_data(self):
		for item_code in ITEMS:
			set_stock(item_code, actual_qty=5)

		frappe.set_user(CUSTOMER_USER)
		self.assertCountEqual(get_items_with_stock_data(), [ITEM, ITEM_IN_SUBGROUP])
		frappe.set_user(SALES_USER)
		self.assertCountEqual(get_items_with_stock_data(), ITEMS)

		frappe.set_user("Administrator")
		frappe.db.set_value("Item", ITEM_IN_SUBGROUP, "disabled", 1)
		frappe.set_user(CUSTOMER_USER)
		self.assertEqual(get_items_with_stock_data(), [ITEM])

		frappe.set_user("Guest")
		self.assertRaises(frappe.PermissionError, get_item_stock_data)

	def test_restricted_item_groups(self):
		set_stock(ITEM, actual_qty=5)
		set_stock(ITEM_IN_SUBGROUP, actual_qty=5)
		customer = frappe.get_doc("Customer", CUSTOMER)
		customer.append("portal_restricted_item_groups", {"item_group": "_Test Item Group B"})
		customer.save()

		frappe.set_user(CUSTOMER_USER)
		self.assertEqual(get_items_with_stock_data(), [ITEM_IN_SUBGROUP])

	def assert_available_qty(self, qty):
		for user in (CUSTOMER_USER, SALES_USER):
			frappe.set_user(user)
			self.assertEqual(get_stock(ITEM), {"is_available": qty > 0, "available_qty": qty, "uom": "_Test UOM"})
		frappe.set_user("Administrator")


def get_stock(item_code):
	return get_item_stock_data()[item_code]


def get_items_with_stock_data():
	return [item_code for item_code in get_item_stock_data() if item_code in ITEMS]


def set_stock(item_code, actual_qty, projected_qty=0, warehouse=WAREHOUSE, **quantities):
	get_bin(item_code, warehouse).db_set({"actual_qty": actual_qty, "projected_qty": projected_qty, **quantities})


def set_stock_settings(show_stock_availability, based_on="Stock Qty"):
	frappe.db.set_single_value("Sales Portal Settings", {
		"show_stock_availability": show_stock_availability,
		"stock_availability_based_on": based_on,
	})
