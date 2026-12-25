import {test, expect} from "../support";

test("a sales person changes the rate and discount, and places the order", async ({page, portal, admin}) => {
	const customer = await admin.make_customer();
	await portal.sign_in(await admin.make_user("Sales User"));
	await portal.select_customer(customer);
	await portal.add_item("Steel Hammer");
	await portal.open_cart();

	const rate = page.getByLabel("Rate", {exact: true});
	const discount = page.getByLabel("Discount", {exact: true});
	await expect(rate).toHaveValue("$100.00");

	await rate.fill("80");
	await rate.press("Enter");
	await expect(portal.total("Grand Total")).toContainText("$80.00");
	await expect(discount).toHaveValue(/^20(\.0)?%$/);

	await discount.fill("25");
	await discount.press("Enter");
	await expect(portal.total("Grand Total")).toContainText("$75.00");
	await expect(rate).toHaveValue("$75.00");

	await portal.place_order();
	await expect(page.getByLabel("Customer", {exact: true})).toHaveValue(customer.customer_name);
	await expect(portal.total("Grand Total")).toContainText("$75.00");
});

test("a rate typed while the cart is loading is kept", async ({page, portal, admin}) => {
	const customer = await admin.make_customer();
	await portal.sign_in(await admin.make_user("Sales User"));
	await portal.select_customer(customer);
	await portal.add_item("Steel Hammer");
	await expect(portal.qty).toHaveValue("1");
	const finish_loading = await portal.hold_cart_loading();
	await portal.open_cart();

	const rate = page.getByLabel("Rate", {exact: true});
	await rate.fill("80");
	await finish_loading();
	await expect(rate).toHaveValue("80");

	await rate.press("Enter");
	await expect(portal.total("Grand Total")).toContainText("$80.00");
});
