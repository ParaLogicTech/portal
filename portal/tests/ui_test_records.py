import frappe
from erpnext.accounts.doctype.pricing_rule.test_pricing_rule import make_item_price
from erpnext.setup.utils import make_global_test_records

from portal.tests.test_pricing_rules import make_free_item_pricing_rule
from portal.tests.utils import COMPANY, make_portal_item

BRAND = "Oakwood"
ITEMS = ["Blue Paint", "Steel Hammer", "Garden Hose", "Hose Nozzle"]
OTHER_PRICE_LIST = "_Test Price List Rest of the World"


def make_ui_test_records():
	"""Makes the records that the tests in playwright/ share. Run it once on a new test site, with `bench execute`"""
	frappe.flags.in_test = True
	make_global_test_records()

	frappe.db.set_single_value("Sales Portal Settings", "company", COMPANY)
	# Placed orders are drafts until a sales user submits them
	frappe.db.set_single_value("Print Settings", "allow_print_for_draft", 1)
	for item in ITEMS:
		make_portal_item(item)

	make_portal_item("Copper Pipe", rate=7391.25)
	make_item_price("Copper Pipe", OTHER_PRICE_LIST, 6182.5)
	make_portal_item("Brass Lamp", hide_from_customer_portal=1)

	frappe.get_doc({"doctype": "Brand", "brand": BRAND}).insert()
	make_portal_item("Door Handle", item_group="_Test Item Group B - 3", brand=BRAND)
	make_portal_item("Door Hinge", item_group="_Test Item Group B - 1")

	make_free_item_pricing_rule(items=[{"item_code": "Garden Hose"}], free_item="Hose Nozzle")
	make_order_email_template()


def make_order_email_template():
	template = frappe.get_doc({
		"doctype": "Email Template",
		"name": "Order Email",
		"subject": "Order {{ name }}",
		"response": "<p>Thank you for order {{ name }}</p>",
	}).insert()
	frappe.db.set_single_value("Sales Portal Settings", "sales_order_email_template", template.name)
