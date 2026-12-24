import {test, expect} from "../support";

test("a customer signs in and places an order", async ({page, portal, admin}) => {
	const customer = await admin.make_customer();
	await portal.sign_in(customer.user);
	await expect(page.getByRole("button", {name: customer.customer_name})).toBeVisible();

	await portal.search_items("Hammer");
	await expect(portal.item("Blue Paint")).toBeHidden();
	await portal.item("Steel Hammer").click();
	await portal.set_qty(3, "_Test UOM 1");
	await expect(page.getByText("$3,000.00", {exact: true})).toBeVisible();

	await portal.open_cart();
	await expect(portal.total("Grand Total")).toContainText("3,000.00");

	const order = await portal.place_order();
	await expect(page.getByRole("heading", {name: order})).toBeVisible();
	await expect(page.getByLabel("Customer")).toHaveValue(customer.customer_name);
	await expect(page.getByText("3 _Test UOM 1", {exact: true})).toBeVisible();
	await expect(portal.total("Grand Total")).toContainText("3,000.00");
});

test("a quantity changed just before opening the cart is kept", async ({page, portal, admin}) => {
	const customer = await admin.make_customer();
	await portal.sign_in(customer.user);
	await expect(page.getByRole("button", {name: customer.customer_name})).toBeVisible();

	await portal.item("Steel Hammer").click();
	await portal.set_qty(3, "_Test UOM 1");
	await portal.open_cart();
	await expect(portal.total("Grand Total")).toContainText("3,000.00");
});
