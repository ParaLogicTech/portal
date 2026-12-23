import frappe
from frappe.utils import get_system_timezone

from portal.permissions import is_system_user
from portal.utils import get_sales_portal_company


@frappe.whitelist(allow_website=True)
def get_settings():
	settings_doc = frappe.get_cached_doc("Sales Portal Settings", None)
	user_info = frappe.db.get_value("User", frappe.session.user, ["full_name", "user_image", "time_zone"], as_dict=True)
	price_list_settings = frappe.get_cached_doc("Price List Settings", None)

	out = frappe._dict({
		"company": get_sales_portal_company(),
		"customer_naming_by": frappe.get_cached_value("Selling Settings", None, "cust_master_name"),
		"stock_availability_based_on": settings_doc.stock_availability_based_on,
		"show_stock_availability": settings_doc.show_stock_availability,
		"show_item_prices": settings_doc.show_item_prices,
		"sales_order_email_template": settings_doc.sales_order_email_template,
		"default_item_list_view_type": settings_doc.default_item_list_view_type,
		"customer_item_list_view_type": settings_doc.customer_item_list_view_type,

		# Item Group / Brand Ordering
		"item_group_order": price_list_settings.get_exploded_item_group_order(),
		"brand_order": price_list_settings.brand_order,

		# Permissions
		"is_system_user": is_system_user(),

		# Formatting settings
		"number_format": frappe.get_system_settings("number_format"),
		"rounding_method": frappe.get_system_settings("rounding_method"),
		"date_format": frappe.get_system_settings("date_format"),
		"float_precision": frappe.get_system_settings("float_precision"),
		"currency_precision": frappe.get_system_settings("currency_precision"),
		"first_day_of_the_week": frappe.get_system_settings("first_day_of_the_week"),
		"system_timezone": get_system_timezone(),
		"user_timezone": user_info.time_zone if user_info else None,

		# Profile
		"user_full_name": user_info.full_name if user_info else frappe.session.user,
		"user_image": user_info.user_image if user_info else None,
	})

	return out
