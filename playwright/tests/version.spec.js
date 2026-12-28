import {test, expect} from "../support";

const PAGE_URL = "**/assets/portal/sales-portal/index.html";

test.beforeEach(async ({page, portal, customer}) => {
	await page.clock.install();
	await page.reload();
	await portal.wait_for_socket();
});

test("a tab with an old version asks to reload", async ({page}) => {
	await serve_new_version(page);
	await check_version(page);
	await expect(page.getByText("New Version Available")).toBeVisible();

	const reloaded = page.waitForEvent("load");
	await page.getByRole("button", {name: "Reload"}).click();
	await reloaded;
});

test("reloading keeps a quantity that was just typed", async ({page, portal}) => {
	await portal.add_item("Steel Hammer");
	await expect(portal.qty).toHaveValue("1");
	await portal.open_cart();
	await serve_new_version(page);
	await check_version(page);

	await portal.qty.fill("4");
	const reloaded = page.waitForEvent("load");
	await page.getByRole("button", {name: "Reload"}).click();
	await reloaded;
	await expect(portal.qty).toHaveValue("4");
});

test("a tab with the latest version doesn't ask to reload", async ({page}) => {
	await check_version(page);
	await expect(page.getByText("New Version Available")).toBeHidden();
});

test("a tab doesn't ask to reload while the new version is being built", async ({page}) => {
	await page.route(PAGE_URL, (route) => route.fulfill({status: 404}));
	await check_version(page);
	await expect(page.getByText("New Version Available")).toBeHidden();
});

async function serve_new_version(page) {
	await page.route(PAGE_URL, async (route) => {
		const response = await route.fetch();
		const body = (await response.text()).replace(/assets\/index-[\w-]+\.js/, "assets/index-NewBuild.js");
		await route.fulfill({response, body});
	});
}

/** Skips to the next check */
async function check_version(page) {
	const checked = page.waitForResponse(PAGE_URL);
	await page.clock.fastForward("16:00");
	await (await checked).finished();
	// Lets the page show the message
	await page.evaluate(() => new Promise((resolve) => setTimeout(resolve, 100)));
}
