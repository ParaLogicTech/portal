import {expect} from "@playwright/test";

export class SalesPortal {
	constructor(page) {
		this.page = page;
	}

	async sign_in({email, password}) {
		await this.page.goto("/login?redirect-to=/sales-portal");
		await this.page.getByRole("textbox", {name: "Email"}).fill(email);
		await this.page.getByLabel("Password", {exact: true}).fill(password);
		await this.page.getByRole("button", {name: "Login", exact: true}).click();
		await this.page.waitForURL("**/sales-portal/items");
	}

	/** Searches first, since the list shows only the first items of each group */
	async add_item(item_name) {
		await this.search_items(item_name);
		await expect(this.item(item_name)).toBeVisible();
		// Groups go away once the search is applied. Applying it later would cancel opening the cart.
		await expect(this.page.getByRole("button", {name: "Show All"})).toHaveCount(0);
		await this.item(item_name).click();
	}

	async search_items(text) {
		await this.page.getByPlaceholder("Search by Item Name").fill(text);
	}

	/** The item's card in the item list */
	item(item_name) {
		return this.page.getByRole("heading", {name: item_name, exact: true});
	}

	/** Selects a customer, in place of `current` if one is selected */
	async select_customer(customer, current = null) {
		await this.page.getByRole("button", {name: current?.customer_name || "Select Customer"}).click();
		await this.page.getByRole("dialog").getByText(customer.customer_name).click();
		await expect(this.page.getByRole("dialog")).toBeHidden();
		await expect(this.page.getByRole("button", {name: customer.customer_name})).toBeVisible();
	}

	async open_cart() {
		await this.page.getByRole("button", {name: "Open Order Cart"}).click();
		await this.page.waitForURL("**/sales-portal/cart");
	}

	/** Holds back the cart's next loads until the returned function is called, which waits for one to finish */
	async hold_cart_loading() {
		const url = "**/api/method/portal.sales_portal.api.cart.get_cart*";
		let release;
		const released = new Promise((resolve) => release = resolve);
		await this.page.route(url, async (route) => {
			await released;
			await route.continue();
		});

		return async () => {
			const loaded = this.page.waitForResponse((response) => response.url().includes("cart.get_cart"));
			release();
			await (await loaded).finished();
			// Lets the page show the loaded cart
			await this.page.evaluate(() => new Promise((resolve) => setTimeout(resolve, 100)));
		};
	}

	async set_qty(qty, uom) {
		await this.qty.fill(String(qty));
		await this.uom.selectOption(uom);
	}

	/** The quantity and UOM fields of the items in the cart that can be changed */
	get qty() {
		return this.page.getByRole("spinbutton", {name: "Quantity"});
	}

	get uom() {
		return this.page.getByRole("combobox", {name: "UOM"});
	}

	/** Waits until the page gets live updates */
	async wait_for_socket() {
		await this.page.waitForFunction(() => window.$socket?.connected);
	}

	total(label) {
		return this.page.getByText(label, {exact: true}).locator("..");
	}

	/** Places the order in the cart and returns the Sales Order's name */
	async place_order() {
		await this.page.getByRole("button", {name: "Submit Order"}).click();
		await this.page.getByRole("dialog").getByRole("button", {name: "Confirm"}).click();
		await expect(this.page.getByRole("heading", {name: "Sales Order"})).toBeVisible();
		return decodeURIComponent(new URL(this.page.url()).pathname.split("/").pop());
	}

	/** Puts the items of the open order in the cart */
	async reorder() {
		await this.page.getByLabel("Reorder", {exact: true}).click();
		await this.page.getByRole("dialog").getByRole("button", {name: "Confirm Reorder"}).click();
		await this.page.waitForURL("**/sales-portal/cart");
	}
}
