import {test, expect} from "../support";

test("items are filtered by brand until the filters are reset", async ({page, portal, customer}) => {
	const cards = page.locator(".item-card");
	await expect(cards.nth(1)).toBeVisible();

	const brand = page.getByPlaceholder("Filter by Brand");
	await brand.click();
	await page.getByRole("option", {name: "Oakwood", exact: true}).click();
	await expect(cards).toHaveCount(1);
	await expect(portal.item("Door Handle")).toBeVisible();
	await expect(page).toHaveURL(/brand=Oakwood/);

	await page.getByRole("button", {name: "Reset", exact: true}).click();
	await expect(cards.nth(1)).toBeVisible();
	await expect(brand).toHaveValue("");
	await expect(page).not.toHaveURL(/brand=/);
});

test("items are filtered by item group and sub group", async ({page, portal, customer}) => {
	await expect(page.getByPlaceholder("Filter by Sub Group")).toBeHidden();
	await page.getByPlaceholder("Filter by Item Group").click();
	await page.getByRole("option", {name: "_Test Item Group B", exact: true}).click();
	await expect(portal.item("Door Handle")).toBeVisible();
	await expect(portal.item("Door Hinge")).toBeVisible();
	await expect(portal.item("Steel Hammer")).toBeHidden();

	await page.getByPlaceholder("Filter by Sub Group").click();
	await page.getByRole("option", {name: "_Test Item Group B - 3", exact: true}).click();
	await expect(portal.item("Door Hinge")).toBeHidden();
	await expect(portal.item("Door Handle")).toBeVisible();
});

test("a brand is typed into its filter and cleared", async ({page, portal, customer}) => {
	const cards = page.locator(".item-card");
	await expect(cards.nth(1)).toBeVisible();

	const brand = page.getByPlaceholder("Filter by Brand");
	await brand.focus();
	await expect(page.getByRole("option", {name: "Oakwood", exact: true})).toBeVisible();
	await page.keyboard.type("oak");
	await page.keyboard.press("Enter");
	await expect(brand).toHaveValue("Oakwood");
	await expect(cards).toHaveCount(1);

	await page.getByTitle("Clear").click();
	await expect(brand).toHaveValue("");
	await expect(page.getByRole("option")).toHaveCount(0);
	await expect(cards.nth(1)).toBeVisible();
});
