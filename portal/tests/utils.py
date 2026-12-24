import frappe
from erpnext.accounts.doctype.pricing_rule.test_pricing_rule import make_item_price
from erpnext.stock.doctype.item.test_item import make_item
from erpnext.tests.utils import get_user_with_roles
from frappe.tests.utils import FrappeTestCase

# New carts get the site's default currency and price list, so the tests use those
COMPANY = "_Test Company 1"
CURRENCY = "USD"
WAREHOUSE = "_Test Warehouse 2 - _TC1"
PRICE_LIST = "Standard Selling"

CUSTOMER = "_Test Portal Customer"
OTHER_CUSTOMER = "_Test Portal Customer 2"
CUSTOMER_USER = "test_portal_customer@example.com"
OTHER_CUSTOMER_USER = "test_portal_customer_2@example.com"
SALES_USER = "test_portal_sales_user@example.com"

ITEM = "_Test Portal Item"
ITEM_IN_SUBGROUP = "_Test Portal Item In Subgroup"
ITEM_HIDDEN_FROM_CUSTOMERS = "_Test Portal Item Hidden From Customers"
ITEM_NOT_IN_PORTAL = "_Test Portal Item Not In Portal"
ITEMS = [ITEM, ITEM_IN_SUBGROUP, ITEM_HIDDEN_FROM_CUSTOMERS, ITEM_NOT_IN_PORTAL]


class PortalTestCase(FrappeTestCase):
	"""Has two customers with a portal user each, a sales user, and items that customers can and can't see.
	Each test's changes are rolled back."""

	@classmethod
	def setUpClass(cls):
		super().setUpClass()

		frappe.db.set_single_value("Sales Portal Settings", "company", COMPANY)

		get_user_with_roles(SALES_USER, "Sales User")
		make_portal_customer(CUSTOMER, CUSTOMER_USER)
		make_portal_customer(OTHER_CUSTOMER, OTHER_CUSTOMER_USER)

		make_portal_item(ITEM)
		make_portal_item(ITEM_IN_SUBGROUP, item_group="_Test Item Group B - 3")
		make_portal_item(ITEM_HIDDEN_FROM_CUSTOMERS, hide_from_customer_portal=1)
		make_portal_item(ITEM_NOT_IN_PORTAL, show_in_sales_portal=0)

	def setUp(self):
		frappe.db.savepoint("before_portal_test")
		# A savepoint rollback leaves changed customers, roles and settings in the cache
		self.addCleanup(frappe.clear_document_cache, "Customer", CUSTOMER)
		self.addCleanup(frappe.clear_document_cache, "Customer", OTHER_CUSTOMER)
		self.addCleanup(frappe.clear_cache, user=CUSTOMER_USER)
		self.addCleanup(frappe.clear_document_cache, "Sales Portal Settings", "Sales Portal Settings")
		self.addCleanup(frappe.db.rollback, save_point="before_portal_test")
		self.addCleanup(frappe.set_user, "Administrator")


def make_portal_customer(customer_name, user):
	get_user_with_roles(user, "Customer")

	return frappe.get_doc({
		"doctype": "Customer",
		"customer_name": customer_name,
		"customer_type": "Individual",
		"customer_group": "_Test Customer Group",
		"territory": "_Test Territory",
		"portal_users": [{"user": user, "user_contact": get_user_contact(user)}],
	}).insert()


def make_portal_item(item_code, rate=100, **values):
	"""Costs `rate` per _Test UOM, and is also sold in _Test UOM 1, which is 10 of them"""
	make_item(item_code, {
		"item_group": "_Test Item Group",
		"stock_uom": "_Test UOM",
		"uom_conversion_graph": [{"from_qty": 10, "from_uom": "_Test UOM", "to_qty": 1, "to_uom": "_Test UOM 1"}],
		"item_defaults": [{"company": COMPANY, "default_warehouse": WAREHOUSE}],
		"show_in_sales_portal": 1,
		**values,
	})
	make_item_price(item_code, PRICE_LIST, rate)


def set_customer_price_list(rate):
	"""Gives CUSTOMER a price list of its own, in which ITEM costs `rate`"""
	price_list = "_Test Price List Rest of the World"
	frappe.db.set_value("Customer", CUSTOMER, "default_price_list", price_list)

	user = frappe.session.user
	frappe.set_user("Administrator")
	make_item_price(ITEM, price_list, rate)
	frappe.set_user(user)


def get_user_contact(user):
	return frappe.db.get_value("Contact", {"user": user})


def make_address(customer):
	return frappe.get_doc({
		"doctype": "Address",
		"address_title": customer,
		"address_type": "Office",
		"address_line1": "Station Road",
		"city": "_Test City",
		"state": "Test State",
		"country": "India",
		"links": [{"link_doctype": "Customer", "link_name": customer}],
	}).insert().name
