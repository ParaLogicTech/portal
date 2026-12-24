import erpnext
import frappe
from erpnext.accounts.doctype.pricing_rule.utils import get_applied_pricing_rules, is_product_discount_rule_free_item
from frappe.utils import cint


def get_sales_portal_company():
	return (
		frappe.get_cached_value("Sales Portal Settings", None, "company")
		or erpnext.get_default_company()
	)


def set_thumbnail_for_line_items(doc_dict):
	for row in doc_dict.get("items"):
		if not row.get("item_code"):
			continue

		item_doc = frappe.get_cached_doc("Item", row.item_code)
		row.thumbnail = row.get("thumbnail") or item_doc.get("thumbnail")
		row.image = row.get("image") or item_doc.get("image")


def set_is_mix_and_match_for_line_items(doc_dict):
	for row in doc_dict.get("items"):
		row.mix_and_match = cint(is_mix_and_match(row))


def is_pricing_rule_free_item(row):
	"""A free item row added by a Pricing Rule. Mix and match makes rows that were added to the cart free instead"""
	return is_product_discount_rule_free_item(row) and not is_mix_and_match(row)


def is_mix_and_match(row):
	for pricing_rule in get_applied_pricing_rules(row.get("pricing_rules")):
		try:
			if frappe.get_cached_doc("Pricing Rule", pricing_rule).get("mix_and_match"):
				return True
		except frappe.DoesNotExistError:
			pass

	return False


def set_print_pricing_rule_descriptions(doc, doc_dict):
	doc.set_pricing_rules_before_print()
	doc_dict.print_pricing_rule_descriptions = doc.get("print_pricing_rule_descriptions") or []
	for dict_row in doc_dict.get("items"):
		doc_row = doc.getone("items", {"name": dict_row.name})
		if not doc_row:
			dict_row.print_pricing_rule_descriptions = []
			continue

		dict_row.print_pricing_rule_descriptions = doc_row.get("print_pricing_rule_descriptions") or []


def notify_portal_users(doc, users=None):
	"""Customers can't subscribe to orders and carts"""
	if frappe.flags.in_patch or not doc.customer:
		return

	customer = frappe.get_cached_doc("Customer", doc.customer)
	if customer.disabled:
		return

	if users is None:
		users = [d.user for d in customer.portal_users]

	message = {"modified": doc.modified, "doctype": doc.doctype, "name": doc.name}
	for user in users:
		frappe.publish_realtime("portal_doc_update", message, user=user, after_commit=True)
