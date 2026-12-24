import {test, expect} from "../support";
import {SalesPortal} from "../support/sales_portal";

test("a customer with hidden prices gets none, on the pages or from the server", async ({page, portal, admin}) => {
	const customer = await admin.make_customer({hide_item_prices_from_customer_portal: 1});
	const responses = [];
	page.on("response", (response) => {
		if (response.url().includes("/api/method/portal.")) {
			responses.push(response.text());
		}
	});

	await portal.sign_in(customer.user);
	await portal.add_item("Copper Pipe");
	await expect(portal.qty).toHaveValue("1");
	await expect_no_prices(page);

	await portal.open_cart();
	await expect(portal.qty).toHaveValue("1");
	await expect_no_prices(page);

	await portal.place_order();
	await expect(page.getByText("1 _Test UOM", {exact: true})).toBeVisible();
	await expect_no_prices(page);

	const data = (await Promise.all(responses)).join("\n");
	expect(data).toContain("Copper Pipe");
	expect(data).not.toContain("7391.25");
	expect(data).not.toContain("Seven Thousand");
});

test("a user with two customers sees the prices of the one they choose", async ({page, portal, admin}) => {
	const first = await admin.make_customer();
	const second = await admin.make_customer({default_price_list: "_Test Price List Rest of the World"}, first.user);

	const prices = page.waitForResponse((response) => response.url().includes("get_item_prices"));
	await portal.sign_in(first.user);
	expect((await (await prices).json()).message.item_prices_map).toEqual({});
	await portal.search_items("Copper Pipe");
	await expect(portal.item("Copper Pipe")).toBeVisible();
	await expect_no_prices(page);

	await portal.select_customer(first);
	await expect(visible_text(page, "$7,391.25")).toBeVisible();

	await portal.select_customer(second, first);
	await expect(visible_text(page, "$6,182.50")).toBeVisible();
	await expect(visible_text(page, "$7,391.25")).toBeHidden();
});

test("a customer can't find or add an item hidden from customers", async ({page, portal, customer}) => {
	await portal.search_items("Steel Hammer");
	await expect(portal.item("Steel Hammer")).toBeVisible();
	await portal.search_items("Brass Lamp");
	await expect(page.getByText("No Items Found")).toBeVisible();

	const status = await page.evaluate(async (customer) => {
		const response = await fetch("/api/method/portal.sales_portal.api.cart.update_item_qty", {
			method: "POST",
			headers: {"Content-Type": "application/json", "X-Frappe-CSRF-Token": window.csrf_token},
			body: JSON.stringify({customer, item_code: "Brass Lamp", qty: 1}),
		});
		return response.status;
	}, customer.name);
	expect(status).toBe(403);
});

test("a customer can't open another customer's order", async ({browser, portal, customer, admin}) => {
	await portal.add_item("Steel Hammer");
	await portal.open_cart();
	const order = await portal.place_order();

	const context = await browser.newContext();
	const page = await context.newPage();
	const other_customer = await admin.make_customer();
	await new SalesPortal(page).sign_in(other_customer.user);

	const response = page.waitForResponse((response) => response.url().includes("orders.get_sales_order?"));
	await page.goto(`/sales-portal/orders/${order}`);
	expect((await response).status()).toBe(403);
	await expect(page.getByText("Error Loading Sales Order")).toBeVisible();
	await expect(page.getByText("Steel Hammer")).toBeHidden();
	await context.close();
});

async function expect_no_prices(page) {
	await expect(page.getByText("$")).toHaveCount(0);
}

/** Item cards have their price twice: the grid view's and the list view's, one of them hidden */
function visible_text(page, text) {
	return page.getByText(text).filter({visible: true});
}
