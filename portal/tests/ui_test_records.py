import frappe
from erpnext.setup.utils import make_global_test_records

from portal.tests.test_pricing_rules import make_free_item_pricing_rule
from portal.tests.utils import COMPANY, make_portal_item

ITEMS = ["Blue Paint", "Steel Hammer", "Garden Hose", "Hose Nozzle"]


def make_ui_test_records():
	"""Makes the records that the tests in playwright/ share. Run it once on a new test site, with `bench execute`"""
	frappe.flags.in_test = True
	make_global_test_records()

	frappe.db.set_single_value("Sales Portal Settings", "company", COMPANY)
	# Placed orders are drafts until a sales user submits them
	frappe.db.set_single_value("Print Settings", "allow_print_for_draft", 1)
	for item in ITEMS:
		make_portal_item(item)

	make_free_item_pricing_rule(items=[{"item_code": "Garden Hose"}], free_item="Hose Nozzle")
