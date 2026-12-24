from . import __version__ as app_version

app_name = "portal"
app_title = "Sales Portal"
app_publisher = "ParaLogic"
app_description = "Portal for Sales Persons and Customers"
app_email = "info@paralogic.io"
app_license = "GNU General Public License (v3)"
required_apps = ["ParaLogicTech/erpnext"]

# Whitelisted methods are for desk users; mark any a website user needs with @frappe.whitelist(allow_website=True)
desk_only_whitelist = True

website_route_rules = [
	{"from_route": "/sales-portal/<path:app_path>", "to_route": "sales-portal"},
]

get_website_user_home_page = "portal.permissions.get_user_home_page"

add_to_apps_screen = [
	{
		"name": "sales-portal",
		"logo": "/assets/portal/images/sales-portal-logo-rounded.svg",
		"title": "Sales Portal",
		"route": "/sales-portal",
		"has_permission": "portal.permissions.has_sales_portal_app_permission",
	},
]

doc_events = {
	"Customer": {
		"validate": "portal.overrides.customer_hooks.customer_validate",
		"on_update": "portal.overrides.customer_hooks.customer_on_update",
	},
	"User": {
		"validate": "portal.overrides.user_hooks.validate_customer_role",
	},
	"Sales Order": {
		"on_submit": "portal.overrides.sales_order_hooks.sales_order_on_submit",
		"on_change": "portal.overrides.sales_order_hooks.sales_order_on_change",
		"after_delete": "portal.overrides.sales_order_hooks.sales_order_on_change",
		"before_print": "portal.overrides.sales_order_hooks.sales_order_before_print",
	},
	"Item": {
		"validate": "portal.overrides.item_hooks.item_validate",
	},
	"Item Group": {
		"validate": "portal.overrides.item_hooks.item_group_validate",
	},
	"Brand": {
		"validate": "portal.overrides.item_hooks.brand_validate",
	},
}

doctype_js = {
	"Customer": "overrides/customer_hooks.js",
}

additional_doctype_permissions = {
	"Customer": [{"role": "Customer", "read": 1}],
	"Item": [{"role": "Customer", "read": 1}],
	"Item Group": [{"role": "Customer", "read": 1}],
	"Brand": [{"role": "Customer", "read": 1}],
	"Sales Person": [{"role": "Customer", "read": 1}],
	"Contact": [{"role": "Customer", "read": 1}],
	"Address": [{"role": "Customer", "read": 1}],
}

has_permission = {
	"Customer": "portal.permissions.has_permission_customer",
	"Item": "portal.permissions.has_permission_item",
	"Item Group": "portal.permissions.has_permission_item_group",
	"Brand": "portal.permissions.has_permission_brand",
	"Sales Person": "portal.permissions.has_permission_sales_person",
	"Sales Order": "portal.permissions.has_permission_sales_order",
	"Cart": "portal.permissions.has_permission_cart",
	"Contact": "portal.permissions.has_permission_contact",
	"Address": "portal.permissions.has_permission_address",
}

has_website_permission = {
	"Sales Order": "portal.permissions.has_website_permission_order",
}

permission_query_conditions = {
	"Customer": "portal.permissions.permission_query_conditions_customer",
	"Item": "portal.permissions.permission_query_conditions_item",
	"Item Group": "portal.permissions.permission_query_conditions_item_group",
	"Brand": "portal.permissions.permission_query_conditions_brand",
	"Sales Person": "portal.permissions.permission_query_conditions_sales_person",
	"Sales Order": "portal.permissions.permission_query_conditions_sales_order",
	"Cart": "portal.permissions.permission_query_conditions_cart",
	"Contact": "portal.permissions.permission_query_conditions_contact",
	"Address": "portal.permissions.permission_query_conditions_address",
}

override_doctype_dashboards = {
	"User": "portal.overrides.user_hooks.override_user_dashboard",
}

scheduler_events = {
	"daily": [
		"portal.overrides.item_hooks.unset_is_new_based_on_date",
	],
}

after_install = "portal.install.after_install"
after_migrate = "portal.install.setup_customer_role_profile"

before_tests = "erpnext.setup.utils.before_tests"

fixtures = [
	{
		"doctype": "Custom Field",
		"filters": {
			"name": ["in", [
				"File-is_portal_optimized",

				"Item-thumbnail",
				"Item-show_in_sales_portal",
				"Item-hide_from_customer_portal",
				"Item-sec_sales_portal",
				"Item-sales_portal_is_new",
				"Item-featured_in_sales_portal",
				"Item-custom_column_break_tfu6q",
				"Item-sales_portal_new_until",

				"Item Group-thumbnail",

				"Brand-thumbnail",

				"Customer-tab_sales_portal",
				"Customer-portal_users",
				"Customer-sec_portal_permissions",
				"Customer-hide_item_prices_from_customer_portal",
				"Customer-custom_column_break_pcbyv",
				"Customer-portal_restricted_item_groups",

				"Sales Order-cart",
				"Sales Order Item-cart_item",
			]],
		},
	},
	{
		"doctype": "Property Setter",
		"filters": {
			"name": ["in", [
				"Item-main-make_attachments_public",
			]],
		},
	},
]
