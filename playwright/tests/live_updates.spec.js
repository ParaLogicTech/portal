import {test, expect} from "../support";
import {SalesPortal} from "../support/sales_portal";

test.beforeEach(async ({portal, customer}) => {
	await portal.add_item("Steel Hammer");
	await expect(portal.qty).toHaveValue("1");
	await portal.open_cart();
});

test("an open order shows changes made to it", async ({page, portal, admin}) => {
	const order = await portal.place_order();
	await expect(page.getByLabel("Remarks")).toHaveValue("");
	await portal.wait_for_socket();

	await admin.update("Sales Order", order, {remarks: "Leave at the gate"});
	await expect(page.getByLabel("Remarks")).toHaveValue("Leave at the gate");
});

test("an open cart shows changes made to it in another tab", async ({context, portal}) => {
	const other_tab = new SalesPortal(await context.newPage());
	await other_tab.page.goto("/sales-portal/cart");
	await expect(other_tab.total("Grand Total")).toContainText("$100.00");
	await other_tab.wait_for_socket();

	await portal.qty.fill("4");
	await expect(other_tab.total("Grand Total")).toContainText("$400.00");
	await expect(other_tab.qty).toHaveValue("4");
});

test("a quantity that's only clicked into takes a change made in another tab", async ({context, portal}) => {
	const other_tab = new SalesPortal(await context.newPage());
	await other_tab.page.goto("/sales-portal/cart");
	await expect(other_tab.total("Grand Total")).toContainText("$100.00");
	await other_tab.wait_for_socket();
	await other_tab.qty.focus();

	await portal.qty.fill("4");
	await expect(other_tab.qty).toHaveValue("4");

	const requests = [];
	other_tab.page.on("request", (request) => requests.push(request.url()));
	await other_tab.qty.blur();
	// Longer than the field waits before it saves
	await other_tab.page.waitForTimeout(500);
	expect(requests.filter((url) => url.includes("cart.update_item_qty"))).toEqual([]);
	await expect(other_tab.total("Grand Total")).toContainText("$400.00");
});
