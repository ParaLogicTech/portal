import {createAlert} from "@/utils/alerts";
import {cart_queue} from "@/data/cart";
import {save_waiting_changes} from "@/mixins/EditableField";

const CHECK_INTERVAL = 15 * 60 * 1000;

// Named after its content, so it changes when the frontend does
const ENTRY_FILE = /\/sales-portal\/assets\/index-[\w-]+\.js/;

const current_entry = get_entry_file(document.head.innerHTML);
let last_check = Date.now();

export function setup_version_check() {
	// Not a built page, e.g. the dev server
	if (!current_entry) {
		return;
	}

	setInterval(check_version_if_due, 60 * 1000);
	// Timers stop while a device sleeps
	document.addEventListener("visibilitychange", check_version_if_due);
}

function check_version_if_due() {
	if (!document.hidden && Date.now() - last_check >= CHECK_INTERVAL) {
		check_version();
	}
}

async function check_version() {
	last_check = Date.now();

	const latest_entry = await get_latest_entry();
	if (latest_entry && latest_entry != current_entry) {
		createAlert({
			id: "new-version",
			title: "New Version Available",
			message: "Reload to get the latest version",
			timeout: Infinity,
			action: {label: "Reload", onClick: reload_page},
			// Reminds after another interval
			on_dismiss: () => last_check = Date.now(),
		});
	}
}

/** Nothing if it can't be read, e.g. offline or during a build */
async function get_latest_entry() {
	try {
		const response = await fetch(`${import.meta.env.BASE_URL}index.html`, {cache: "no-store"});
		return response.ok ? get_entry_file(await response.text()) : null;
	} catch {
		return null;
	}
}

function get_entry_file(html) {
	return html.match(ENTRY_FILE)?.[0];
}

async function reload_page() {
	save_waiting_changes();
	while (cart_queue.pending_actions.length) {
		await cart_queue.promise;
	}
	window.location.reload();
}
