import {test, expect} from "../support";

test("items are filtered by brand until the filters are reset", async ({page, portal, customer}) => {
	const cards = page.locator(".item-card");
	await expect(cards.nth(1)).toBeVisible();

	await page.getByText("Filter by Brand").click();
	await page.getByRole("option", {name: "Oakwood", exact: true}).click();
	await expect(cards).toHaveCount(1);
	await expect(portal.item("Door Handle")).toBeVisible();
	await expect(page).toHaveURL(/brand=Oakwood/);

	await page.getByRole("button", {name: "Reset", exact: true}).click();
	await expect(cards.nth(1)).toBeVisible();
	await expect(page.getByText("Filter by Brand")).toBeVisible();
	await expect(page).not.toHaveURL(/brand=/);
});

test("items are filtered by item group and sub group", async ({page, portal, customer}) => {
	await expect(page.getByText("Filter by Sub Group")).toBeHidden();
	await page.getByText("Filter by Item Group").click();
	await page.getByRole("option", {name: "_Test Item Group B", exact: true}).click();
	await expect(portal.item("Door Handle")).toBeVisible();
	await expect(portal.item("Door Hinge")).toBeVisible();
	await expect(portal.item("Steel Hammer")).toBeHidden();

	await page.getByText("Filter by Sub Group").click();
	await page.getByRole("option", {name: "_Test Item Group B - 3", exact: true}).click();
	await expect(portal.item("Door Hinge")).toBeHidden();
	await expect(portal.item("Door Handle")).toBeVisible();
});
