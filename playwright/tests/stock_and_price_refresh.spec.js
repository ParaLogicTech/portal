import {test, expect} from "../support";

const STOCK = "items.get_item_stock_data";
const PRICES = "items.get_item_prices";

test("an open tab refreshes stock every 15 minutes and prices every hour", async ({page, customer}) => {
	await page.clock.install();
	await page.reload();
	await expect(page.getByRole("button", {name: customer.customer_name})).toBeVisible();
	await page.waitForLoadState("networkidle");

	const requests = [];
	page.on("request", (request) => requests.push(request.url()));
	const count = (method) => requests.filter((url) => url.includes(method)).length;

	await page.clock.fastForward("10:00");
	await page.waitForTimeout(500);
	expect(count(STOCK)).toBe(0);

	await page.clock.fastForward("06:00");
	await expect.poll(() => count(STOCK)).toBe(1);
	expect(count(PRICES)).toBe(0);

	await page.clock.fastForward("45:00");
	await expect.poll(() => count(PRICES)).toBe(1);
});
