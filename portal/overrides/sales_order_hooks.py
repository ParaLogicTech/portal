import frappe

from portal.permissions import hide_prices_before_print


def sales_order_on_submit(doc, method):
	update_cart_status(doc)


def sales_order_before_print(doc, method, print_settings=None):
	hide_prices_before_print(doc)


def update_cart_status(doc):
	if doc.get("cart"):
		cart = frappe.get_doc("Cart", doc.cart)
		cart.set_status(update=True)
		cart.notify_update()
