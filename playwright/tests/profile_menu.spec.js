import {test, expect} from "../support";

test("a sales person opens Desk and logs out from the profile menu", async ({page, portal, admin}) => {
	await portal.sign_in(await admin.make_user("Sales User"));
	await page.getByTitle("Portal User").click();

	const desk = page.waitForEvent("popup");
	await page.getByText("Open Desk").click();
	await expect(await desk).toHaveURL(/\/app/);

	await page.getByTitle("Portal User").click();
	await page.getByRole("menuitem", {name: "Log Out"}).click();
	await expect(page.getByText("Are you sure you want to log out?")).toBeVisible();
	await page.getByRole("dialog").getByRole("button", {name: "Log Out"}).click();
	await page.waitForURL(/\/login\?/);
});

test("a customer's profile menu has no link to Desk", async ({page, customer}) => {
	await page.getByTitle("Portal User").click();
	await expect(page.getByRole("menuitem", {name: "Log Out"})).toBeVisible();
	await expect(page.getByText("Open Desk")).toBeHidden();
});
