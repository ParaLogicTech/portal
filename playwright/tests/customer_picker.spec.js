import {test, expect} from "../support";

test("a sales person picks a customer with the keyboard", async ({page, portal, admin}) => {
	const customer = await admin.make_customer();
	const other = await admin.make_customer({customer_name: `Riverside ${Date.now()}`});
	await portal.sign_in(await admin.make_user("Sales User"));
	await page.getByRole("button", {name: "Select Customer"}).click();

	const dialog = page.getByRole("dialog");
	const search = dialog.getByPlaceholder("Search Customer");
	await expect(search).toBeFocused();
	await expect(dialog.getByText(other.customer_name)).toBeVisible();

	await search.fill(customer.customer_name);
	await expect(dialog.getByText(other.customer_name)).toBeHidden();
	await expect(dialog.getByText(customer.customer_name)).toBeVisible();

	await search.press("ArrowDown");
	await search.press("Enter");
	await expect(dialog).toBeHidden();
	await expect(page.getByRole("button", {name: customer.customer_name})).toBeVisible();
});

test("Escape closes the customer picker without picking one", async ({page, portal, admin}) => {
	await portal.sign_in(await admin.make_user("Sales User"));
	await page.getByRole("button", {name: "Select Customer"}).click();
	await expect(page.getByPlaceholder("Search Customer")).toBeFocused();

	await page.keyboard.press("Escape");
	await expect(page.getByRole("dialog")).toBeHidden();
	await expect(page.getByRole("button", {name: "Select Customer"})).toBeVisible();
});
