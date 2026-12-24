import {defineConfig} from "@playwright/test";

const ci = Boolean(process.env.CI);

export default defineConfig({
	testDir: "./playwright/tests",
	workers: 1,
	forbidOnly: ci,
	retries: ci ? 1 : 0,
	timeout: 60000,
	expect: {timeout: 15000},
	reporter: ci ? [["list"], ["github"], ["html", {open: "never"}]] : [["list"]],
	use: {
		baseURL: process.env.BASE_URL || "http://localhost:8000",
		viewport: {width: 1400, height: 960},
		actionTimeout: 15000,
		navigationTimeout: 30000,
		trace: "on-first-retry",
		screenshot: "only-on-failure",
	},
});
