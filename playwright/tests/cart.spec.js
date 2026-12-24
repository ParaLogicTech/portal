import {test, expect} from "../support";

test.beforeEach(async ({portal, customer}) => {
	await portal.item("Steel Hammer").click();
	await expect(portal.qty).toHaveValue("1");
});

test("changing the quantity and UOM in the cart updates its total", async ({portal}) => {
	await portal.open_cart();
	await expect(portal.total("Grand Total")).toContainText("$100.00");

	await portal.qty.fill("5");
	await expect(portal.total("Grand Total")).toContainText("$500.00");

	await portal.uom.selectOption("_Test UOM 1");
	await expect(portal.total("Grand Total")).toContainText("$5,000.00");
});

test("a quantity changed just before opening the cart is kept", async ({portal}) => {
	await portal.set_qty(3, "_Test UOM 1");
	await portal.open_cart();
	await expect(portal.total("Grand Total")).toContainText("3,000.00");
});
