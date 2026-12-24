import re

import frappe
from frappe import _
from frappe.client import get_list
from frappe.utils import cint, cstr, get_filter, strip_html, validate_email_address

from portal.permissions import (
	are_item_prices_hidden,
	are_prices_hidden_from_user,
	check_customer_permission,
	check_order_permission,
	check_price_conditions,
	get_own_fields,
	get_user_customers,
	is_own_field,
	is_system_user,
	remove_prices_from_dict,
	remove_prices_from_transaction,
	throw_doctype_permission_error,
)
from portal.sales_portal.api.customers import postprocess_address, postprocess_contact
from portal.utils import (
	set_is_mix_and_match_for_line_items,
	set_print_pricing_rule_descriptions,
	set_thumbnail_for_line_items,
)


@frappe.whitelist(allow_website=True)
def get_sales_order_list(
	doctype: str = "Sales Order",
	fields: str | list | None = None,
	filters: str | list | dict | None = None,
	order_by: str | None = None,
	start: int | str = 0,
	limit: int | str = 20,
	group_by: str | None = None,
	parent: str | None = None,
	debug: bool | int = False,
):
	doctype = "Sales Order"
	parent = None

	filters = frappe.parse_json(filters)
	fields = frappe.parse_json(fields)

	if not is_system_user():
		fields = get_own_fields(doctype, fields or [])
	if are_prices_hidden_from_user():
		check_price_conditions(doctype, filters, order_by, group_by)

	if not fields:
		fields = ["name"]
	if "customer" not in fields:
		fields.append("customer")

	if is_system_user():
		out = get_list(
			doctype=doctype,
			fields=fields,
			filters=filters,
			order_by=order_by,
			limit_start=start,
			limit_page_length=limit,
			group_by=group_by,
			parent=parent,
		)
	else:
		out = get_customer_order_list(fields, filters, order_by, group_by, start, limit)

	# Hide Prices if necessary
	customers = set([d.customer for d in out if d.get("customer")])
	hide_customer_item_prices_map = {}
	if customers:
		hide_customer_item_prices_map = dict(frappe.db.sql("""
			select name, hide_item_prices_from_customer_portal
			from `tabCustomer`
			where name in %s
		""", [customers]))

	for d in out:
		hide_customer_item_prices = 0
		if d.customer:
			hide_customer_item_prices = cint(hide_customer_item_prices_map.get(d.customer))

		if are_item_prices_hidden(d.customer, hide_customer_item_prices=hide_customer_item_prices):
			remove_prices_from_dict(d, "Sales Order")

	# Set Sales Person
	sales_order_map = {}
	for d in out:
		sales_order_map[d.name] = d
		d.sales_team = []

	names = list(sales_order_map.keys())
	name_condition = ""
	if filters:
		name_condition = "and parent in %(names)s"

	sales_team_data = []
	if names:
		sales_team_data = frappe.db.sql(f"""
			select parent, sales_person
			from `tabSales Team`
			where parenttype = 'Sales Order' {name_condition}
		""", {"names": names}, as_dict=1)

	for d in sales_team_data:
		if d.parent in sales_order_map:
			sales_order_map[d.parent].sales_team.append(d)

	for d in out:
		d.sales_person = ", ".join(list(set([d.sales_person for d in d.sales_team])))

	return out


def get_customer_order_list(fields, filters, order_by, group_by, start, limit):
	"""Lists the orders of the user's customers. Frappe checks nothing here, since customers have no permission on
	Sales Order, so only the fields of orders and their child tables can be used."""
	check_customer_permission()

	return frappe.get_list(
		"Sales Order",
		fields=fields,
		filters=[*get_order_filters(filters), ["Sales Order", "customer", "in", get_user_customers()]],
		order_by=get_order_sorting(order_by),
		group_by=get_order_sorting(group_by),
		limit_start=start,
		limit_page_length=cint(limit) or 20,
		ignore_permissions=True,
	)


def get_order_filters(filters):
	if isinstance(filters, dict):
		filters = [{fieldname: value} for fieldname, value in filters.items()]

	allowed_doctypes = ["Sales Order"] + [df.options for df in frappe.get_meta("Sales Order").get_table_fields()]

	out = []
	for f in filters or []:
		f = get_filter("Sales Order", f)
		if f.doctype not in allowed_doctypes or not is_own_field(f.doctype, f.fieldname):
			throw_doctype_permission_error(f.doctype)

		out.append([f.doctype, f.fieldname, f.operator, f.value])

	return out


def get_order_sorting(sorting):
	if not sorting:
		return None

	out = []
	for column in sorting.split(","):
		match = re.fullmatch(r"(?:`tabSales Order`\.)?`?(\w+)`?(?:\s+(asc|desc))?", column.strip(), re.IGNORECASE)
		if not match or not is_own_field("Sales Order", match[1]):
			throw_doctype_permission_error("Sales Order")

		out.append(f"`tabSales Order`.`{match[1]}` {match[2] or ''}".strip())

	return ", ".join(out)


@frappe.whitelist(allow_website=True)
def get_sales_order(name: str):
	doc = frappe.get_doc("Sales Order", name)
	check_order_permission(doc)
	return get_output(doc)


def get_output(doc):
	out = frappe._dict({
		"doc": doc,
		"address": None,
		"contact": None,
	})

	if are_item_prices_hidden(doc.customer):
		remove_prices_from_transaction(doc)

	if doc.customer_address:
		out.address = frappe.get_doc("Address", doc.customer_address).as_dict()
		postprocess_address(out.address)

	if doc.contact_person:
		out.contact = frappe.get_doc("Contact", doc.contact_person).as_dict()
		postprocess_contact(out.contact)

	out.doc = out.doc.as_dict()
	set_thumbnail_for_line_items(out.doc)
	set_is_mix_and_match_for_line_items(out.doc)
	set_print_pricing_rule_descriptions(doc, out.doc)

	return out


@frappe.whitelist(allow_website=True)
def get_sales_order_email_template(name: str):
	doc = frappe.get_doc("Sales Order", name)
	check_order_permission(doc)
	return render_sales_order_email_template(doc)


def render_sales_order_email_template(doc):
	# Rendered here instead of through frappe's get_email_template, which requires read permission on Email Template
	# that portal customers don't have. The template is chosen in Sales Portal Settings.
	# Removes prices from doc when they're hidden from the customer.
	email_template = frappe.db.get_single_value("Sales Portal Settings", "sales_order_email_template")
	if not email_template:
		return None

	if are_item_prices_hidden(doc.customer):
		remove_prices_from_transaction(doc)

	context = {"doc": doc}
	context.update(doc.as_dict())
	return frappe.get_cached_doc("Email Template", email_template).get_formatted_email(context)


@frappe.whitelist(allow_website=True)
def send_sales_order_email(
	name: str,
	recipient: str | None = None,
	cc: str | None = None,
	subject: str | None = None,
	message: str | None = None,
):
	from frappe.core.doctype.communication.email import _make

	recipient = cstr(recipient).strip()
	cc = cstr(cc).strip()
	is_customer = not is_system_user()

	doc = frappe.get_doc("Sales Order", name)
	check_order_permission(doc)

	# Validate recipients / Do not let customer set email manually
	if is_customer:
		allowed_recipients = [doc.contact_email, doc.get("contact_email_cc"), frappe.session.user]
		allowed_recipients = [e for e in allowed_recipients if e]

		if not recipient or recipient not in allowed_recipients:
			recipient = doc.contact_email or frappe.session.user
		if cc not in allowed_recipients:
			cc = None

	recipient = cstr(recipient).strip()
	if not recipient:
		frappe.throw(_("Recipient is not provided"))

	recipient = validate_email_address(recipient, throw=True)

	if cc == recipient:
		cc = None

	if cc:
		cc = validate_email_address(cc, throw=True)

	# Set missing message and subject. Customers always get the template's, if there is one
	message = cstr(message)
	if is_customer or (not subject and not strip_html(message)):
		template = render_sales_order_email_template(doc)
		if template:
			subject = template.get("subject")
			message = cstr(template.get("message"))

	if not subject or not strip_html(message):
		frappe.throw(_("Subject and Message cannot be empty"))

	print_format = doc.meta.default_print_format or "Standard"
	print_html = None
	if is_customer and are_item_prices_hidden(doc.customer):
		# Otherwise it's printed while sending, by a system user who sees the prices
		print_html = frappe.get_print("Sales Order", name, print_format)

	_make(
		doctype="Sales Order",
		name=name,
		recipients=[recipient],
		cc=[cc] if cc else None,
		subject=subject,
		content=message,
		send_email=True,
		print_format=print_format,
		print_html=print_html,
		print_letterhead=True,
	)

	out = recipient
	if cc:
		out += f", {cc}"

	return out
