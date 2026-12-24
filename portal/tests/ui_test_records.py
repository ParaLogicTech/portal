import frappe
from erpnext.setup.utils import make_global_test_records

from portal.tests.utils import COMPANY, make_portal_item

ITEMS = ["Blue Paint", "Steel Hammer"]


def make_ui_test_records():
	"""Makes the records that the tests in playwright/ share. Run it once on a new test site, with `bench execute`"""
	frappe.flags.in_test = True
	make_global_test_records()

	frappe.db.set_single_value("Sales Portal Settings", "company", COMPANY)
	for item in ITEMS:
		make_portal_item(item)
