import {toast} from "frappe-ui";
import router from "@/router";
import {session, sessionUser} from "@/data/session";

export function createAlert({title, message, variant = "info", timeout = 5, action, id, on_dismiss}) {
	if (message instanceof Error) {
		message = message.messages?.[0] || message.message;
	}

	toast[variant](title, {
		description: message ? html_to_lines(message) : undefined,
		duration: timeout * 1000,
		action,
		id,
		onDismiss: on_dismiss,
		// At the bottom they'd cover Submit Order
		position: router.currentRoute.value.name == "CartView" ? "top-right" : undefined,
	});
}

/** Toasts keep only inline tags like <b>, so blocks become separate lines */
function html_to_lines(html) {
	return String(html).replace(/<br\s*\/?>|<[uo]l>|<\/(p|div|li)>/gi, "\n").trim();
}

export function handleRequestError(e, title) {
	title = title || "An error occurred";

	if (e.response?.status == 401) {
		redirectToLogin();
		return;
	} else if (e.response?.status == 403) {
		let current_user = sessionUser();
		if (!current_user && session.user) {
			redirectToLogin();
			return;
		}
	}

	createAlert({"title": title, "message": e, "variant": "error"});
}

export function redirectToLogin() {
	createAlert({
		"title": "Session Expired",
		"message": "Redirecting to login page...",
		"variant": "warning",
	});

	setTimeout(() => {
		window.location.href = `/login?redirect-to=${encodeURIComponent(
			window.location.pathname + window.location.search,
		)}`;
	}, 1000);
}
