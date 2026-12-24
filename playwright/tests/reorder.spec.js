import {randomUUID} from "node:crypto";
import {test, expect} from "../support";

test("reordering lists the items that aren't available any more", async ({page, portal, admin}) => {
	const customer = await admin.make_customer();
	const item = `Item ${randomUUID()}`;
	await admin.insert("Item", {
		item_code: item,
		item_name: item,
		item_group: "_Test Item Group",
		stock_uom: "_Test UOM",
		is_stock_item: 0,
		show_in_sales_portal: 1,
	});

	await portal.sign_in(customer.user);
	await portal.search_items(item);
	await portal.item(item).click();
	await portal.open_cart();
	await portal.place_order();

	await admin.post("/api/method/frappe.client.set_value", {
		doctype: "Item",
		name: item,
		fieldname: "show_in_sales_portal",
		value: 0,
	});
	await page.getByLabel("Reorder", {exact: true}).click();
	await page.getByRole("dialog").getByRole("button", {name: "Confirm Reorder"}).click();

	await expect(page.getByText("Items Not Available")).toBeVisible();
	await expect(page.getByText(/^Not added from Order/)).toContainText(item);
	await expect(page.getByText("Items Already Added")).toBeHidden();
});
