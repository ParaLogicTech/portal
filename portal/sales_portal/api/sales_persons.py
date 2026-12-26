import frappe
from frappe.client import get_list


@frappe.whitelist(allow_website=True)
def get_sales_person_list(
	doctype: str = "Sales Person",
	fields: str | list | None = None,
	filters: str | list | dict | None = None,
	order_by: str | None = None,
	start: int | str = 0,
	limit: int | str = 20,
	group_by: str | None = None,
	parent: str | None = None,
):
	doctype = "Sales Person"
	parent = None

	filters = frappe.parse_json(filters)

	return get_list(
		doctype=doctype,
		fields=fields,
		filters=filters,
		order_by=order_by,
		limit_start=start,
		limit_page_length=limit,
		group_by=group_by,
		parent=parent,
	)
