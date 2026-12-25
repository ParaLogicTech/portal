import {test, expect} from "../support";

test("an order is found by its ID and opened from the order history", async ({page, portal, customer}) => {
	await portal.add_item("Steel Hammer");
	await portal.open_cart();
	const order = await portal.place_order();

	await page.getByRole("link", {name: "Order History"}).click();
	const row = page.getByRole("heading", {name: order, exact: true});
	await expect(row).toBeVisible();

	await page.getByPlaceholder("Order ID").fill("No Such Order");
	await expect(row).toBeHidden();
	await page.getByPlaceholder("Order ID").fill(order);
	await row.click();
	await expect(page.getByRole("heading", {name: order})).toBeVisible();
});
