/**
 * Adjusts the editor's HTML for emails, whose paragraphs have margins:
 * list items and table cells hold their text directly, and empty lines keep their height.
 */
export function to_email_html(html) {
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

	return body.innerHTML;
}
