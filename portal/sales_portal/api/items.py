import frappe
from frappe.client import get_list
from frappe.utils import cint, cstr, flt, getdate

from portal.permissions import (
	are_item_prices_hidden,
	are_prices_hidden_from_user,
	check_customer_permission,
	check_price_conditions,
	get_own_fields,
	get_user_customers,
	is_system_user,
	remove_prices_from_dict,
)
from portal.utils import get_sales_portal_company

mandatory_item_fields = ["name", "stock_uom", "sales_uom"]

stock_qty_fields = {
	"Stock Qty": "actual_qty",
	"Available Qty": "available_qty",
	"Projected Qty": "projected_qty",
}


@frappe.whitelist(allow_website=True)
def get_item_list(
	doctype: str = "Item",
	fields: str | list | None = None,
	filters: str | list | dict | None = None,
	order_by: str | None = None,
	start: int | str = 0,
	limit: int | str = 20,
	group_by: str | None = None,
	parent: str | None = None,
):
	doctype = "Item"
	parent = None

	filters = frappe.parse_json(filters)

	fields = frappe.parse_json(fields)
	hide_prices = are_prices_hidden_from_user()
	if hide_prices:
		fields = get_own_fields(doctype, fields or [])
		check_price_conditions(doctype, filters, order_by, group_by)

	# mandatory fields
	if not fields:
		fields = []
	for f in mandatory_item_fields:
		if f not in fields:
			fields.append(f)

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

	items_map = {}
	for item in out:
		items_map[item.name] = item
		item.uoms = []
		if hide_prices:
			remove_prices_from_dict(item, "Item")

	item_codes = list(items_map.keys())
	item_conditions = ""
	if filters:
		item_conditions = "where parent in %(item_codes)s"

	uom_data = []
	if item_codes:
		uom_data = frappe.db.sql(f"""
			select parent, idx, uom, conversion_factor
			from `tabUOM Conversion Detail`
			{item_conditions}
		""", {"item_codes": item_codes}, as_dict=1)

	for uom in uom_data:
		if uom.parent in items_map:
			items_map[uom.parent].uoms.append(uom)

	for item in items_map.values():
		item.uom = item.sales_uom or item.stock_uom
		item.uoms = sorted(item.uoms, key=lambda d: (cint(d.uom != item.uom), d.idx))

	return out


@frappe.whitelist(allow_website=True)
def get_item_group_list(
	doctype: str = "Item Group",
	fields: str | list | None = None,
	filters: str | list | dict | None = None,
	order_by: str | None = None,
	start: int | str = 0,
	limit: int | str = 20,
	group_by: str | None = None,
	parent: str | None = None,
):
	doctype = "Item Group"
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


@frappe.whitelist(allow_website=True)
def get_brand_list(
	doctype: str = "Brand",
	fields: str | list | None = None,
	filters: str | list | dict | None = None,
	order_by: str | None = None,
	start: int | str = 0,
	limit: int | str = 20,
	group_by: str | None = None,
	parent: str | None = None,
):
	doctype = "Brand"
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


@frappe.whitelist(allow_website=True)
def get_item_prices(customer: str | None = None):
	from erpnext.accounts.party import get_default_price_list, get_party_default_currency
	from erpnext.stock.report.item_prices.item_prices import get_item_price_data, process_filters

	from portal.permissions import permission_query_conditions_item

	frappe.has_permission("Item", "read", throw=True)
	check_customer_permission(customer, throw=True)

	out = frappe._dict({
		"item_prices_map": {},
		"price_list": None,
		"price_list_currency": None,
	})

	if are_item_prices_hidden(customer):
		return out

	# Portal customers only get their own prices
	if not customer and not is_system_user() and get_user_customers():
		return out

	# Determine Price List
	company = get_sales_portal_company()
	party_currency = get_party_default_currency("Customer", customer, company)
	out.price_list = get_default_price_list("Customer", customer, currency=party_currency)

	if not out.price_list:
		return out

	# Get Price Data
	date = getdate()
	filters = process_filters({
		"date": date,
		"customer": customer,
		"selected_price_list": out.price_list,
		"buying_selling": "Selling",
		"only_prices": 1,
		"filter_items_without_price": 1,
	})

	item_permission_cond = cstr(permission_query_conditions_item()).replace("`tabItem`", "`item`")
	item_prices_map, price_lists = get_item_price_data(filters,
		ignore_permissions=True, additional_conditions=item_permission_cond)

	# Prepare Output
	out.price_list_currency = frappe.get_cached_value("Price List", out.price_list, "currency")

	copy_fields = [
		"item_code",
		"price_list_rate",
		"uom",
		"stock_uom",
		"pricing_rule_rate",
		"discount_percentage",
		"discount_amount",
		"pricing_rule_free_item",
		"pricing_rule_mix_and_match",
		"pricing_rule_free_qty",
		"pricing_rule_buy_qty",
		"pricing_rule_free_item_uom",
		"pricing_rule_description",
		"pricing_rule_conditional",
	]

	out.item_prices_map = {}
	for item_code, d in item_prices_map.items():
		price_data = {f: d.get(f) for f in copy_fields}
		price_data["price_list_rate"] = d.print_price_list_rate
		out.item_prices_map[item_code] = price_data

	return out


@frappe.whitelist(allow_website=True)
def get_item_stock_data():
	from erpnext.stock.doctype.bin.bin import bin_qty_fields
	from erpnext.stock.doctype.item.item import convert_item_uom_for

	from portal.permissions import permission_query_conditions_item

	frappe.has_permission("Item", "read", throw=True)

	settings = frappe.get_cached_doc("Sales Portal Settings")
	if settings.show_stock_availability == "Hide Stock Availability":
		return {}

	show_qty = settings.show_stock_availability == "Show Availability with Qty"
	qty_field = stock_qty_fields.get(settings.stock_availability_based_on, "actual_qty")

	item_permission_cond = cstr(permission_query_conditions_item()).replace("`tabItem`", "`item`")
	item_permission_cond = f" and {item_permission_cond}" if item_permission_cond else ""

	qty_columns = ", ".join(f"sum(bin.{f}) as {f}" for f in bin_qty_fields)

	bin_data = frappe.db.sql(f"""
		select bin.item_code,
			{qty_columns},
			item.stock_uom,
			item.sales_uom
		from `tabBin` bin
		inner join `tabItem` item on item.name = bin.item_code
		where item.disabled = 0 {item_permission_cond}
		group by bin.item_code
		having sum(bin.actual_qty) != 0 or sum(bin.projected_qty) != 0
	""", as_dict=1)

	if qty_field == "available_qty":
		set_available_qty(bin_data)

	out = {}
	for d in bin_data:
		uom = d.sales_uom or d.stock_uom
		qty = convert_item_uom_for(d[qty_field], d.item_code, d.stock_uom, uom)

		out[d.item_code] = {"is_available": flt(qty, 2) > 0}
		if show_qty:
			out[d.item_code].update({"available_qty": qty, "uom": uom})

	return out


def set_available_qty(bin_data):
	"""Stock that isn't reserved for or packed for anyone, summed over the item's warehouses"""
	from erpnext.stock.stock_availability import get_reservations_covered_by_production, set_availability

	covered_qty_map = {}
	for (item_code, _warehouse), qty_by_order in get_reservations_covered_by_production().items():
		covered_qty_map[item_code] = covered_qty_map.get(item_code, 0) + sum(qty_by_order.values())

	for d in bin_data:
		d.reserved_qty_covered_by_production = covered_qty_map.get(d.item_code, 0)
		set_availability(d)
