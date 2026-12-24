import {test, expect} from "../support";

test.beforeEach(async ({page, portal, customer}) => {
	await portal.item("Steel Hammer").click();
	await portal.set_qty(3, "_Test UOM 1");
	await expect(page.getByText("$3,000.00", {exact: true})).toBeVisible();
	await portal.open_cart();
	await portal.place_order();
});

test("reordering puts the order's items in the cart", async ({page, portal}) => {
	await page.getByLabel("Reorder", {exact: true}).click();
	await page.getByRole("dialog").getByRole("button", {name: "Confirm Reorder"}).click();

	await page.waitForURL("**/sales-portal/cart");
	await expect(portal.qty).toHaveValue("3");
	await expect(portal.uom).toHaveValue("_Test UOM 1");
	await expect(portal.total("Grand Total")).toContainText("3,000.00");
});

test("the Print button downloads the order's PDF", async ({page}) => {
	const pdf = page.context().waitForEvent("response", (response) => response.url().includes("download_pdf"));
	await page.getByLabel("Print", {exact: true}).click();

	const response = await pdf;
	expect(response.status()).toBe(200);
	expect(response.headers()["content-type"]).toContain("application/pdf");
});
