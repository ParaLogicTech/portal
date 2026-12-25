import {test, expect} from "../support";

test("a customer emails their order with the template's message", async ({page, portal, customer}) => {
	await portal.add_item("Steel Hammer");
	await portal.open_cart();
	const order = await portal.place_order();
	const emails = await catch_emails(page);

	const dialog = await open_email_dialog(page);
	await expect(dialog.getByPlaceholder("Recipient")).toHaveValue(customer.user.email);
	await expect(dialog.getByLabel("Subject")).toHaveValue(`Order ${order}`);
	await expect(dialog.getByLabel("Subject")).toBeDisabled();
	await expect(dialog.getByText(`Thank you for order ${order}`)).toBeVisible();

	await dialog.getByRole("button", {name: "Send"}).click();
	await expect(page.getByText("Email Sent")).toBeVisible();
	await expect(dialog).toBeHidden();
	expect(emails).toHaveLength(1);
	expect(emails[0]).toMatchObject({name: order, recipient: customer.user.email, subject: `Order ${order}`});
	expect(emails[0].message).toContain(`Thank you for order ${order}`);
});

test("a sales person writes the email's recipients, subject and message", async ({page, portal, admin}) => {
	const customer = await admin.make_customer();
	await portal.sign_in(await admin.make_user("Sales User"));
	await portal.select_customer(customer);
	await portal.add_item("Steel Hammer");
	await portal.open_cart();
	const order = await portal.place_order();
	const emails = await catch_emails(page);

	const dialog = await open_email_dialog(page);
	await expect(dialog.getByLabel("Subject")).toHaveValue(`Order ${order}`);
	await dialog.getByLabel("To", {exact: true}).fill("buyer@example.com");
	await dialog.getByLabel("Cc", {exact: true}).fill("accounts@example.com");
	await dialog.getByLabel("Subject").fill("Your order");
	const message = dialog.getByRole("textbox", {name: "Message"});
	await expect(message).toContainText(`Thank you for order ${order}`);
	await message.click();
	await page.keyboard.press("Control+End");
	await page.keyboard.type(" See you soon.");

	await dialog.getByRole("button", {name: "Send"}).click();
	await expect(dialog).toBeHidden();
	expect(emails).toHaveLength(1);
	expect(emails[0]).toMatchObject({
		name: order,
		recipient: "buyer@example.com",
		cc: "accounts@example.com",
		subject: "Your order",
	});
	expect(emails[0].message).toContain("See you soon.");
});

async function open_email_dialog(page) {
	await page.getByLabel("Email", {exact: true}).click();
	return page.getByRole("dialog");
}

/** Keeps emails from being sent, since the test site has no email account. Returns what would have been sent. */
async function catch_emails(page) {
	const emails = [];
	await page.route("**/api/method/portal.sales_portal.api.orders.send_sales_order_email", async (route) => {
		const email = route.request().postDataJSON();
		emails.push(email);
		await route.fulfill({json: {message: email.recipient}});
	});
	return emails;
}
