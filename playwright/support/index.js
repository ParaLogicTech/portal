import {test as base, expect} from "@playwright/test";
import {Admin} from "./admin";
import {SalesPortal} from "./sales_portal";

export const test = base.extend({
	admin: async ({playwright, baseURL}, use) => {
		const request = await playwright.request.newContext({baseURL});
		const admin = new Admin(request);
		await admin.login();
		await use(admin);
		await request.dispose();
	},

	portal: async ({page}, use) => {
		await use(new SalesPortal(page));
	},

	/** A new customer, signed in and selected in the portal */
	customer: async ({page, admin, portal}, use) => {
		const customer = await admin.make_customer();
		await portal.sign_in(customer.user);
		await expect(page.getByRole("button", {name: customer.customer_name})).toBeVisible();
		await use(customer);
	},
});

export {expect};
