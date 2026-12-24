import frappe

from portal.sales_portal.api.cart import get_cart
from portal.sales_portal.api.items import get_item_list
from portal.tests.utils import (
	CUSTOMER,
	CUSTOMER_USER,
	ITEM,
	ITEM_HIDDEN_FROM_CUSTOMERS,
	ITEM_IN_SUBGROUP,
	ITEM_NOT_IN_PORTAL,
	ITEMS,
	OTHER_CUSTOMER,
	OTHER_CUSTOMER_USER,
	SALES_USER,
	PortalTestCase,
	get_user_contact,
	make_address,
)


class TestPermissions(PortalTestCase):
	def test_methods_are_for_desk_users(self):
		unmarked_method = frappe.whitelist()(lambda: None)

		frappe.set_user(SALES_USER)
		frappe.is_whitelisted(unmarked_method)

		frappe.set_user(CUSTOMER_USER)
		self.assertRaises(frappe.PermissionError, frappe.is_whitelisted, unmarked_method)
		frappe.is_whitelisted(get_cart)

	def test_customers(self):
		frappe.set_user(CUSTOMER_USER)
		self.assertEqual(frappe.get_list("Customer", pluck="name"), [CUSTOMER])
		self.assertTrue(frappe.has_permission("Customer", doc=CUSTOMER))
		self.assertFalse(frappe.has_permission("Customer", doc=OTHER_CUSTOMER))

		frappe.set_user(SALES_USER)
		customers = frappe.get_list("Customer", filters={"name": ["in", [CUSTOMER, OTHER_CUSTOMER]]}, pluck="name")
		self.assertCountEqual(customers, [CUSTOMER, OTHER_CUSTOMER])

	def test_disabled_customer(self):
		frappe.db.set_value("Customer", CUSTOMER, "disabled", 1)

		frappe.set_user(CUSTOMER_USER)
		self.assertEqual(frappe.get_list("Customer"), [])
		self.assertFalse(frappe.has_permission("Customer", doc=CUSTOMER))

	def test_items(self):
		frappe.set_user(CUSTOMER_USER)
		self.assertCountEqual(get_listed_items(), [ITEM, ITEM_IN_SUBGROUP])
		self.assertTrue(frappe.has_permission("Item", doc=ITEM))
		self.assertFalse(frappe.has_permission("Item", doc=ITEM_HIDDEN_FROM_CUSTOMERS))
		self.assertFalse(frappe.has_permission("Item", doc=ITEM_NOT_IN_PORTAL))

		frappe.set_user(SALES_USER)
		self.assertCountEqual(get_listed_items(), ITEMS)

	def test_restricted_item_groups(self):
		customer = frappe.get_doc("Customer", CUSTOMER)
		customer.append("portal_restricted_item_groups", {"item_group": "_Test Item Group B"})
		customer.save()

		frappe.set_user(CUSTOMER_USER)
		self.assertEqual(get_listed_items(), [ITEM_IN_SUBGROUP])
		self.assertFalse(frappe.has_permission("Item", doc=ITEM))
		self.assertCountEqual(
			frappe.get_list("Item Group", pluck="name"),
			["All Item Groups", "_Test Item Group B", "_Test Item Group B - 3"],
		)

		frappe.set_user(OTHER_CUSTOMER_USER)
		self.assertCountEqual(get_listed_items(), [ITEM, ITEM_IN_SUBGROUP])

	def test_brands(self):
		brands = {ITEM: "_Test Portal Brand", ITEM_HIDDEN_FROM_CUSTOMERS: "_Test Portal Hidden Brand"}
		for item_code, brand in brands.items():
			frappe.get_doc({"doctype": "Brand", "brand": brand}).insert()
			frappe.db.set_value("Item", item_code, "brand", brand)

		frappe.set_user(CUSTOMER_USER)
		listed_brands = frappe.get_list("Brand", filters={"name": ["in", list(brands.values())]}, pluck="name")
		self.assertEqual(listed_brands, ["_Test Portal Brand"])
		self.assertFalse(frappe.has_permission("Brand", doc="_Test Portal Hidden Brand"))

	def test_sales_persons(self):
		frappe.db.set_value("Customer", CUSTOMER, "account_manager", "_Test Sales Person")

		frappe.set_user(CUSTOMER_USER)
		self.assertEqual(frappe.get_list("Sales Person", pluck="name"), ["_Test Sales Person"])

		frappe.set_user(OTHER_CUSTOMER_USER)
		self.assertEqual(frappe.get_list("Sales Person"), [])

	def test_addresses_and_contacts(self):
		address = make_address(CUSTOMER)
		other_address = make_address(OTHER_CUSTOMER)

		frappe.set_user(CUSTOMER_USER)
		self.assertEqual(frappe.get_list("Address", pluck="name"), [address])
		self.assertFalse(frappe.has_permission("Address", doc=other_address))

		self.assertEqual(frappe.get_list("Contact", pluck="name"), [get_user_contact(CUSTOMER_USER)])
		self.assertFalse(frappe.has_permission("Contact", doc=get_user_contact(OTHER_CUSTOMER_USER)))


def get_listed_items():
	return [d.name for d in get_item_list(filters={"name": ["in", ITEMS]})]
