import frappe
from erpnext.accounts.doctype.pricing_rule.test_pricing_rule import create_pricing_rule

from portal.sales_portal.api.cart import change_cart_customer, get_cart, place_order, reorder_items, update_item_qty
from portal.sales_portal.api.items import get_item_prices
from portal.tests.utils import (
	COMPANY,
	CURRENCY,
	CUSTOMER,
	CUSTOMER_USER,
	ITEM,
	ITEM_HIDDEN_FROM_CUSTOMERS,
	ITEM_IN_SUBGROUP,
	OTHER_CUSTOMER,
	SALES_USER,
	PortalTestCase,
)


class TestPricingRules(PortalTestCase):
	def test_discount(self):
		make_pricing_rule(discount_percentage=10, min_qty=5)

		frappe.set_user(CUSTOMER_USER)
		cart = add_to_cart(ITEM, qty=4)
		self.assertEqual((cart["items"][0].rate, cart.grand_total), (100, 400))

		cart = add_to_cart(ITEM, qty=5)
		self.assertEqual((cart["items"][0].discount_percentage, cart["items"][0].rate, cart.grand_total), (10, 90, 450))
		self.assert_order_matches_cart(cart)

	def test_discount_is_removed_below_min_qty(self):
		make_pricing_rule(discount_percentage=10, min_qty=5)

		frappe.set_user(CUSTOMER_USER)
		add_to_cart(ITEM, qty=5)
		self.assertEqual(add_to_cart(ITEM, qty=2).grand_total, 200)

	def test_pricing_rule_for_customer(self):
		make_pricing_rule(discount_percentage=10, applicable_for="Customer", customer=CUSTOMER)

		frappe.set_user(SALES_USER)
		cart = add_to_cart(ITEM)
		self.assertEqual(cart.grand_total, 90)
		self.assertEqual(change_cart_customer(OTHER_CUSTOMER, cart.name)["doc"].grand_total, 100)

	def test_free_item(self):
		make_free_item_pricing_rule()

		for user in (CUSTOMER_USER, SALES_USER):
			frappe.set_user(user)
			self.assertEqual(get_rows(add_to_cart(ITEM, qty=1)), [(ITEM, 1, 0, 100)])

			cart = add_to_cart(ITEM, qty=2)
			self.assertEqual(get_rows(cart), [(ITEM, 2, 0, 100), (ITEM_IN_SUBGROUP, 1, 1, 0)])
			self.assertEqual(cart.grand_total, 200)
			self.assertEqual([d.mix_and_match for d in cart["items"]], [0, 0])

			# Loading it again doesn't change the free item
			self.assertEqual(get_rows(get_cart(cart_id=cart.name)["doc"]), get_rows(cart))
			self.assert_order_matches_cart(cart)

	def test_free_item_is_removed_with_its_item(self):
		make_free_item_pricing_rule()

		frappe.set_user(CUSTOMER_USER)
		add_to_cart(ITEM, qty=2)
		self.assertEqual(get_rows(add_to_cart(ITEM, qty=1)), [(ITEM, 1, 0, 100)])

		add_to_cart(ITEM, qty=2)
		self.assertEqual(get_rows(add_to_cart(ITEM, qty=0)), [])

	def test_free_item_with_paid_row(self):
		make_free_item_pricing_rule()
		rows = [(ITEM, 2, 0, 100), (ITEM_IN_SUBGROUP, 1, 1, 0)]

		for user in (CUSTOMER_USER, SALES_USER):
			for paid_row_first in (True, False):
				frappe.set_user(user)
				if paid_row_first:
					add_to_cart(ITEM_IN_SUBGROUP, qty=3)
				add_to_cart(ITEM, qty=2)
				for qty in (3, 5):
					cart = add_to_cart(ITEM_IN_SUBGROUP, qty=qty)
					self.assertCountEqual(get_rows(cart), [*rows, (ITEM_IN_SUBGROUP, qty, 0, 100)])
					self.assertEqual(cart.grand_total, 200 + qty * 100)

				cart = add_to_cart(ITEM_IN_SUBGROUP, qty=0)
				self.assertCountEqual(get_rows(cart), rows)

				cart = add_to_cart(ITEM_IN_SUBGROUP, qty=1)
				self.assertEqual(cart.grand_total, 300)
				self.assert_order_matches_cart(cart)

	def test_free_row_cannot_be_changed(self):
		make_free_item_pricing_rule()

		frappe.set_user(CUSTOMER_USER)
		free_row = add_to_cart(ITEM, qty=2)["items"][1]
		for qty, paid_rows in ((0, []), (4, [(ITEM_IN_SUBGROUP, 4, 0, 100)])):
			cart = update_item_qty(ITEM_IN_SUBGROUP, qty, customer=CUSTOMER, row_id=free_row.name)["doc"]
			self.assertCountEqual(get_rows(cart), [(ITEM, 2, 0, 100), (ITEM_IN_SUBGROUP, 1, 1, 0), *paid_rows])

	def test_same_item_free(self):
		make_free_item_pricing_rule(free_item=None, same_item=1)

		frappe.set_user(CUSTOMER_USER)
		for qty in (2, 4):
			cart = add_to_cart(ITEM, qty=qty)
			self.assertEqual(get_rows(cart), [(ITEM, qty, 0, 100), (ITEM, 1, 1, 0)])
		self.assert_order_matches_cart(cart)

		frappe.set_user(CUSTOMER_USER)
		add_to_cart(ITEM, qty=2)
		self.assertEqual(get_rows(add_to_cart(ITEM, qty=0)), [])

	def test_reorder(self):
		make_free_item_pricing_rule()

		frappe.set_user(CUSTOMER_USER)
		cart = add_to_cart(ITEM, qty=2)
		sales_order = place_order(customer=CUSTOMER, cart_id=cart.name)["sales_order"]
		out = reorder_items(sales_order, customer=CUSTOMER)
		self.assertEqual(out["no_of_items_added"], 1)
		self.assertEqual(get_rows(out["doc"]), get_rows(cart))

		# Without the Pricing Rule, the free item is not added as a paid one
		add_to_cart(ITEM, qty=0)
		frappe.db.set_value("Pricing Rule", {"free_item": ITEM_IN_SUBGROUP}, "disable", 1)
		self.assertEqual(get_rows(reorder_items(sales_order, customer=CUSTOMER)["doc"]), [(ITEM, 2, 0, 100)])

	def test_free_item_hidden_from_customers(self):
		make_free_item_pricing_rule(free_item=ITEM_HIDDEN_FROM_CUSTOMERS)

		frappe.set_user(CUSTOMER_USER)
		cart = add_to_cart(ITEM, qty=2)
		self.assertEqual(get_rows(cart), [(ITEM, 2, 0, 100), (ITEM_HIDDEN_FROM_CUSTOMERS, 1, 1, 0)])
		self.assert_order_matches_cart(cart)

	def test_mix_and_match(self):
		frappe.db.set_value("Item Price", {"item_code": ITEM_IN_SUBGROUP}, "price_list_rate", 50)
		make_mix_and_match_pricing_rule()

		frappe.set_user(CUSTOMER_USER)
		add_to_cart(ITEM, qty=2)
		cart = add_to_cart(ITEM_IN_SUBGROUP, qty=1)
		self.assertCountEqual(get_rows(cart), [(ITEM, 2, 0, 100), (ITEM_IN_SUBGROUP, 1, 1, 0)])
		self.assertEqual([d.mix_and_match for d in cart["items"]], [1, 1])

		# 2 of the 6 are free: the cheapest first
		cart = add_to_cart(ITEM, qty=5)
		self.assertCountEqual(get_rows(cart), [(ITEM, 4, 0, 100), (ITEM, 1, 1, 0), (ITEM_IN_SUBGROUP, 1, 1, 0)])
		self.assertEqual(cart.grand_total, 400)
		self.assert_order_matches_cart(cart)

	def test_mix_and_match_is_undone(self):
		make_mix_and_match_pricing_rule()

		frappe.set_user(CUSTOMER_USER)
		add_to_cart(ITEM, qty=2)
		add_to_cart(ITEM_IN_SUBGROUP, qty=1)
		cart = add_to_cart(ITEM, qty=1)
		self.assertCountEqual(get_rows(cart), [(ITEM, 1, 0, 100), (ITEM_IN_SUBGROUP, 1, 0, 100)])
		self.assertEqual(cart.grand_total, 200)

	def test_item_prices(self):
		make_pricing_rule(discount_percentage=10)
		make_free_item_pricing_rule(title="_Test Free Item", items=[{"item_code": ITEM_IN_SUBGROUP}], free_item=ITEM)

		frappe.set_user(CUSTOMER_USER)
		prices = get_item_prices(CUSTOMER).item_prices_map
		self.assertEqual((prices[ITEM]["price_list_rate"], prices[ITEM]["pricing_rule_rate"]), (100, 90))
		free_item_price = prices[ITEM_IN_SUBGROUP]
		self.assertEqual(
			[free_item_price[f] for f in ("pricing_rule_free_item", "pricing_rule_buy_qty", "pricing_rule_free_qty")],
			[ITEM, 2, 1],
		)

	def assert_order_matches_cart(self, cart):
		sales_order = place_order(customer=CUSTOMER, cart_id=cart.name)["sales_order"]
		sales_order = frappe.get_doc("Sales Order", sales_order)
		self.assertEqual(get_rows(sales_order), get_rows(cart))
		self.assertEqual(sales_order.grand_total, cart.grand_total)

		# Saving it in the desk keeps the prices and free items
		frappe.set_user("Administrator")
		sales_order.save()
		self.assertEqual(get_rows(sales_order), get_rows(cart))
		self.assertEqual(sales_order.grand_total, cart.grand_total)


def make_mix_and_match_pricing_rule():
	"""Buy 2 of either item, get 1 free"""
	make_pricing_rule(
		items=[{"item_code": ITEM}, {"item_code": ITEM_IN_SUBGROUP}],
		price_or_product_discount="Product",
		mixed_conditions=1,
		mix_and_match=1,
		buy_qty=2,
		free_qty=1,
		free_qty_recursive=1,
	)


def make_free_item_pricing_rule(**values):
	"""Buy 2 of ITEM, get 1 ITEM_IN_SUBGROUP free"""
	make_pricing_rule(**{
		"price_or_product_discount": "Product",
		"free_item": ITEM_IN_SUBGROUP,
		"buy_qty": 2,
		"free_qty": 1,
		**values,
	})


def make_pricing_rule(**values):
	create_pricing_rule(**{"company": COMPANY, "currency": CURRENCY, "items": [{"item_code": ITEM}], **values})


def add_to_cart(item_code, qty=1):
	return update_item_qty(item_code, qty, customer=CUSTOMER)["doc"]


def get_rows(doc):
	return [(d.item_code, d.qty, d.is_free_item, d.rate) for d in doc.get("items")]
