import {test, expect} from "../support";

test.use({viewport: {width: 390, height: 844}});

test("a customer changes and removes a cart item on a phone", async ({page, portal, customer}) => {
	await portal.add_item("Steel Hammer");
	await page.getByRole("link", {name: "Cart"}).click();
	await expect(portal.qty).toHaveValue("1");
	await portal.set_qty(3, "_Test UOM 1");
	await expect(portal.total("Grand Total")).toContainText("3,000.00");

	await page.locator("button:has(.lucide-ellipsis-vertical-icon)").click();
	await page.getByRole("menuitem", {name: "Remove"}).click();
	await expect(page.getByText("Order is empty")).toBeVisible();
});

test("the profile menu opens from More on a phone", async ({page, customer}) => {
	await page.getByRole("button", {name: "More", exact: true}).click();
	await expect(page.getByRole("menuitem", {name: "Log Out"})).toBeVisible();
});

test("the empty order history's message shows on a phone", async ({page, customer}) => {
	await page.getByRole("link", {name: "History"}).click();
	await expect(page.getByText("No orders found")).toBeInViewport({ratio: 1});
});
