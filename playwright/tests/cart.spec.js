import {test, expect} from "../support";

test.beforeEach(async ({portal, customer}) => {
	await portal.add_item("Steel Hammer");
	await expect(portal.qty).toHaveValue("1");
});

test("changing the quantity and UOM in the cart updates its total", async ({portal}) => {
	await portal.open_cart();
	await expect(portal.total("Grand Total")).toContainText("$100.00");

	await portal.qty.fill("5");
	await expect(portal.total("Grand Total")).toContainText("$500.00");

	await portal.uom.selectOption("_Test UOM 1");
	await expect(portal.total("Grand Total")).toContainText("$5,000.00");
});

test("a quantity changed just before opening the cart is kept", async ({portal}) => {
	await portal.set_qty(3, "_Test UOM 1");
	await portal.open_cart();
	await expect(portal.total("Grand Total")).toContainText("3,000.00");
});

test("the remarks and delivery date are kept in the cart and on the order", async ({page, portal}) => {
	const delivery_date = new Date(Date.now() + 30 * 24 * 60 * 60 * 1000).toISOString().slice(0, 10);
	await portal.open_cart();

	await change_field(page, "Remarks", "Leave at the gate");
	await change_field(page, "Expected Delivery Date", delivery_date);
	await page.reload();
	await expect(page.getByLabel("Remarks")).toHaveValue("Leave at the gate");
	await expect(page.getByLabel("Expected Delivery Date")).toHaveValue(delivery_date);

	await portal.place_order();
	await expect(page.getByLabel("Remarks")).toHaveValue("Leave at the gate");
	await expect(page.getByLabel("Expected Delivery Date")).toHaveValue(delivery_date);
});

test("remarks typed while the cart is loading are kept", async ({page, portal}) => {
	let finish_loading;
	const loading = new Promise((resolve) => finish_loading = resolve);
	await page.route("**/api/method/portal.sales_portal.api.cart.get_cart*", async (route) => {
		await loading;
		await route.continue();
	});
	await portal.open_cart();

	const loaded = page.waitForResponse((response) => response.url().includes("cart.get_cart"));
	await page.getByLabel("Remarks").fill("Leave at the gate");
	finish_loading();
	await loaded;
	const saved = page.waitForResponse((response) => response.url().includes("cart.update_cart_value"));
	await page.getByLabel("Remarks").blur();
	expect((await saved).ok()).toBeTruthy();
	await page.reload();
	await expect(page.getByLabel("Remarks")).toHaveValue("Leave at the gate");
});

test("the cart is cleared from its menu", async ({page, portal}) => {
	await portal.open_cart();
	await expect(portal.qty).toHaveCount(1);
	await page.locator("button:has(.lucide-ellipsis-icon)").click();
	await page.getByRole("button", {name: "Clear Cart"}).click();
	await page.getByRole("dialog").getByRole("button", {name: "Confirm"}).click();
	await expect(page.getByText("Order Cart Cleared")).toBeVisible();
	await expect(portal.qty).toHaveCount(0);
});

async function change_field(page, label, value) {
	const saved = page.waitForResponse((response) => response.url().includes("cart.update_cart_value"));
	await page.getByLabel(label).fill(value);
	await page.getByLabel(label).blur();
	expect((await saved).ok()).toBeTruthy();
}
