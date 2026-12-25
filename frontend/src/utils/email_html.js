/**
 * Adjusts the editor's HTML for emails, whose paragraphs have margins:
 * list items and table cells hold their text directly, and empty lines keep their height.
 * With tight lines, paragraphs get no margins.
 */
export function to_email_html(html, tight_lines = false) {
	const body = new DOMParser().parseFromString(html || "", "text/html").body;

	for (const p of body.querySelectorAll("li > p:first-child, td > p:only-child, th > p:only-child")) {
		if (!p.parentElement.querySelector(":scope > p ~ p")) {
			p.replaceWith(...p.childNodes);
		}
	}

	// The editor keeps an empty line after a list or table
	if (body.childElementCount > 1 && body.lastElementChild.matches("p:empty")) {
		body.lastElementChild.remove();
	}

	for (const p of body.querySelectorAll("p:empty")) {
		p.append(document.createElement("br"));
	}

	if (tight_lines) {
		for (const p of body.querySelectorAll("p")) {
			p.style.setProperty("margin", "0", "important");
		}
	}

	return body.innerHTML;
}

/** Empties the blank lines of an email template, which the editor would show as two lines each */
export function to_editor_html(html) {
	const body = new DOMParser().parseFromString(html || "", "text/html").body;

	for (const br of body.querySelectorAll("p > br:only-child")) {
		if (!br.parentElement.textContent.trim()) {
			br.remove();
		}
	}

	return body.innerHTML;
}

/** Desk's editor wraps its text in .ql-editor, whose paragraphs have no margins in emails */
export function has_tight_lines(html) {
	return new DOMParser().parseFromString(html || "", "text/html").querySelector(".ql-editor") !== null;
}
