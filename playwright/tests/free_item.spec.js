import {test, expect} from "../support";

// A Pricing Rule gives a free Hose Nozzle with 2 Garden Hoses. Both cost $100.
test.beforeEach(async ({page, portal, customer}) => {
	await portal.add_item("Garden Hose");
	await portal.qty.fill("2");
	await expect(free_row(page)).toBeVisible();
});

test("the item card and the cart change only the paid row of an item that's also free", async ({page, portal}) => {
	await page.getByRole("button", {name: "List View"}).click();
	await portal.search_items("Hose Nozzle");
	const card = page.locator(".item-card", {has: portal.item("Hose Nozzle")});
	const card_qty = card.getByRole("spinbutton", {name: "Quantity"});
	await expect(card_qty).toHaveValue("0");
	await expect(card).toContainText("In Cart: 1 _Test UOM");

	await card_qty.fill("3");
	await expect(card).toContainText("In Cart: 4 _Test UOM");
	await expect(card_qty).toHaveValue("3");

	// The free row has no fields
	await portal.open_cart();
	await expect(portal.qty).toHaveCount(2);
	await expect(page.getByText("1 _Test UOM", {exact: true})).toBeVisible();
	await expect(portal.total("Grand Total")).toContainText("$500.00");

	const paid_qty = portal.qty.nth(1);
	await expect(paid_qty).toHaveValue("3");
	await paid_qty.fill("5");
	await expect(portal.total("Grand Total")).toContainText("$700.00");
	await expect(free_row(page)).toBeVisible();

	await paid_qty.fill("0");
	await paid_qty.press("Tab");
	await expect(portal.total("Grand Total")).toContainText("$200.00");
	await expect(portal.qty).toHaveCount(1);
	await expect(portal.qty).toHaveValue("2");
	await expect(free_row(page)).toBeVisible();
});

test("an item with a paid and a free row is ordered and reordered as both", async ({page, portal}) => {
	await portal.add_item("Hose Nozzle");
	await expect(portal.qty).toHaveCount(2);
	await portal.qty.nth(1).fill("3");
	await expect(page.getByText("$300.00", {exact: true})).toBeVisible();

	await portal.open_cart();
	await portal.place_order();
	for (const qty of [1, 2, 3]) {
		await expect(page.getByText(`${qty} _Test UOM`, {exact: true})).toBeVisible();
	}
	await expect(free_row(page)).toBeVisible();
	await expect(page.getByText("$300.00", {exact: true})).toBeVisible();
	await expect(portal.total("Grand Total")).toContainText("$500.00");

	await portal.reorder();
	await expect(portal.qty).toHaveCount(2);
	await expect(portal.qty.nth(0)).toHaveValue("2");
	await expect(portal.qty.nth(1)).toHaveValue("3");
	await expect(free_row(page)).toBeVisible();
	await expect(portal.total("Grand Total")).toContainText("$500.00");
});

test("reordering an order's free item doesn't add it as a paid row", async ({page, portal}) => {
	await portal.open_cart();
	await portal.place_order();
	await expect(portal.total("Grand Total")).toContainText("$200.00");

	await portal.reorder();
	await expect(portal.total("Grand Total")).toContainText("$200.00");
	await expect(portal.qty).toHaveCount(1);
	await expect(free_row(page)).toBeVisible();
});

/** The rate of the only free row */
function free_row(page) {
	return page.getByText("Free", {exact: true});
}
