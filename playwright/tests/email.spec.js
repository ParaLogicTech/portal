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

test("an edited email keeps the template's tight lines and colours", async ({page, portal, admin}) => {
	const template = '<div class="ql-editor read-mode"><p>Dear Buyer,</p><p><br></p><p>Order <strong style="color: rgb(230, 0, 0);">received</strong>.</p>'
		+ "<p>Order #: 1</p></div>";
	await page.route("**/api/method/portal.sales_portal.api.orders.get_sales_order_email_template*", async (route) => {
		await route.fulfill({json: {message: {subject: "Your order", message: template}}});
	});

	const customer = await admin.make_customer();
	await portal.sign_in(await admin.make_user("Sales User"));
	await portal.select_customer(customer);
	await portal.add_item("Steel Hammer");
	await portal.open_cart();
	await portal.place_order();
	const emails = await catch_emails(page);

	let dialog = await open_email_dialog(page);
	await dialog.getByLabel("To", {exact: true}).fill("buyer@example.com");
	await expect(dialog.getByText("Order received.")).toBeVisible();
	const tops = await dialog.getByRole("textbox", {name: "Message"}).locator("p").evaluateAll(
		lines => lines.map(line => line.getBoundingClientRect().top),
	);
	expect(tops).toHaveLength(4);
	const line_height = tops[3] - tops[2];
	expect(tops[2] - tops[0]).toBeCloseTo(line_height * 2, 0);
	await dialog.getByRole("button", {name: "Send"}).click();
	await expect(dialog).toBeHidden();

	dialog = await open_email_dialog(page);
	await dialog.getByText("Order #: 1").click();
	await page.keyboard.press("End");
	await page.keyboard.type("23");
	await dialog.getByRole("button", {name: "Send"}).click();
	await expect(dialog).toBeHidden();

	expect(emails[0].message).toBe(template);
	const tight = (text) => `<p style="margin: 0px !important;">${text}</p>`;
	const order_received = 'Order <span style="color: rgb(230, 0, 0);"><strong>received</strong></span>.';
	expect(emails[1].message).toBe(["Dear Buyer,", "<br>", order_received, "Order #: 123"].map(tight).join(""));
});

test("the email dialog's close button closes it", async ({page, portal, customer}) => {
	await portal.add_item("Steel Hammer");
	await portal.open_cart();
	const order = await portal.place_order();

	const dialog = await open_email_dialog(page);
	await expect(dialog.getByText(`Thank you for order ${order}`)).toBeVisible();
	await dialog.getByRole("button", {name: "Close"}).click();
	await expect(dialog).toBeHidden();
});

test("an email opened before its order has loaded gets the template", async ({page, portal, customer}) => {
	await portal.add_item("Steel Hammer");
	await portal.open_cart();
	const order = await portal.place_order();

	let load_order;
	const wait = new Promise(resolve => load_order = resolve);
	await page.route("**/api/method/portal.sales_portal.api.orders.get_sales_order?*", async (route) => {
		await wait;
		await route.continue();
	});
	await page.reload();
	const dialog = await open_email_dialog(page);
	await expect(dialog.getByLabel("Subject")).toHaveValue("");
	await expect(dialog.getByPlaceholder("Recipient")).toHaveValue("");
	load_order();
	await expect(dialog.getByPlaceholder("Recipient")).toHaveValue(customer.user.email);
	await expect(dialog.getByLabel("Subject")).toHaveValue(`Order ${order}`);
	await expect(dialog.getByText(`Thank you for order ${order}`)).toBeVisible();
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
