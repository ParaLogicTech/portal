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

	for (const heading of body.querySelectorAll("[data-toc-id]")) {
		heading.removeAttribute("id");
		heading.removeAttribute("data-toc-id");
	}

	// The editor gives images their full height, which stretches the ones with a width
	for (const img of body.querySelectorAll("img[width]")) {
		img.removeAttribute("height");
	}

	if (tight_lines) {
		for (const p of body.querySelectorAll("p")) {
			p.style.setProperty("margin", "0", "important");
		}
	}

	return body.innerHTML;
}

/** Turns an email template into HTML that the editor keeps the look of */
export function to_editor_html(html) {
	const body = new DOMParser().parseFromString(html || "", "text/html").body;

	convert_desk_editor_classes(body);
	convert_divs(body);
	move_text_styles_to_spans(body);

	// The editor would show blank lines as two lines each
	for (const br of body.querySelectorAll("p > br:only-child")) {
		if (!br.parentElement.textContent.trim()) {
			br.remove();
		}
	}

	return body.innerHTML;
}

/** Desk's editor writes alignment and indents as classes, and bullets as items of a numbered list */
function convert_desk_editor_classes(body) {
	for (const el of body.querySelectorAll("[class*='ql-align-'], [class*='ql-indent-']")) {
		const align = el.className.match(/ql-align-(\w+)/)?.[1];
		if (align) {
			el.style.textAlign = align;
		}

		const indent = el.className.match(/ql-indent-(\d)/)?.[1];
		if (indent && el.tagName != "LI") {
			el.style.paddingLeft = `${indent * 3}em`;
		}
	}

	for (const list of body.querySelectorAll("ol:has(> li[data-list='bullet'])")) {
		let current = null;
		for (const item of [...list.children]) {
			const tag = item.dataset.list == "bullet" ? "UL" : "OL";
			if (current?.tagName != tag) {
				current = document.createElement(tag);
				list.before(current);
			}
			current.append(item);
		}
		list.remove();
	}
}

/** The editor turns divs of text into paragraphs, which have margins, and drops their style */
function convert_divs(body) {
	for (const div of body.querySelectorAll("div:not(:has(div, p, table, ul, ol, h1, h2, h3, h4, h5, h6, blockquote, hr))")) {
		const p = document.createElement("p");
		p.style.cssText = `margin: 0; ${div.style.cssText}`;
		p.append(...div.childNodes);
		div.replaceWith(p);
	}
}

/** The editor keeps the style of spans, but not of bold, italic, underlined or linked text */
function move_text_styles_to_spans(body) {
	for (const el of body.querySelectorAll(["strong", "b", "em", "i", "u", "s", "a"].map(tag => `${tag}[style]`).join())) {
		const span = document.createElement("span");
		span.style.cssText = el.style.cssText;
		span.append(...el.childNodes);
		el.append(span);
		el.removeAttribute("style");
	}
}

/** Desk's editor wraps its text in .ql-editor, whose paragraphs have no margins in emails */
export function has_tight_lines(html) {
	return new DOMParser().parseFromString(html || "", "text/html").querySelector(".ql-editor") !== null;
}
