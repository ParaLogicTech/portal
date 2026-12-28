import {computed, watch} from "vue";
import {createListResource, createResource, debounce} from "frappe-ui";
import {handleRequestError} from "@/utils/alerts";
import {on_doctype_list_update} from "@/socket";
import {settings} from "@/data/settings";
import {reactive} from "vue";
import {get_customer} from "@/data/customers";
import {cart} from "@/data/cart";

const STOCK_REFRESH_INTERVAL = 15 * 60 * 1000;
const PRICE_REFRESH_INTERVAL = 60 * 60 * 1000;

// Item Data
export const item_list = createListResource({
	doctype: "Item",
	cache: "Items",
	url: "portal.sales_portal.api.items.get_item_list",
	fields: [
		"name",
		"item_name",
		"image",
		"thumbnail",
		"item_group",
		"brand",
		"stock_uom",
		"sales_uom",
		"disabled",
		"end_of_life",
		"is_sales_item",
		"is_stock_item",
		"show_in_sales_portal",
		"featured_in_sales_portal",
		"sales_portal_is_new",
	],
	orderBy: "sales_portal_is_new desc, featured_in_sales_portal desc, name asc",
	pageLength: 99999,
	transform(items) {
		return items.map((d) => {
			d.item_code = d.name;

			d.is_end_of_life = d.end_of_life && moment().isSameOrAfter(moment(d.end_of_life), "date");
			d.item_group_heading = computed(() => get_item_group_print_heading(d.item_group));

			d.route = {
				name: "Item",
				params: {
					item_code: d.name,
				},
			};

			return d;
		});
	},
});

export const get_item = (item_code) => {
	return (item_list.dataMap || {})[item_code];
};

export const active_items = computed(() => {
	let active_items = (item_list.data || []).filter((item) => {
		return (
			!item.disabled
			&& item.is_sales_item
			&& !item.is_end_of_life
			&& item.show_in_sales_portal
			&& (settings.value.is_system_user || !item.hide_from_customer_portal)
		);
	});

	let customer = cart.selected_customer;
	if (customer) {
		let customer_obj = get_customer(customer);
		if (customer_obj?.portal_restricted_item_groups?.length) {
			active_items = active_items.filter((item) => {
				return customer_obj.portal_restricted_item_groups.some((ig_filter) => {
					return in_item_group(item.item_group, ig_filter);
				});
			});
		}
	}

	return active_items;
});

// Item Group Data
export const item_group_list = createListResource({
	doctype: "Item Group",
	cache: "Item Groups",
	url: "portal.sales_portal.api.items.get_item_group_list",
	fields: [
		"name",
		"parent_item_group",
		"lft",
		"rgt",
		"image",
		"is_print_heading",
		"thumbnail",
	],
	orderBy: "name",
	pageLength: 99999,
});

export const get_item_group_print_heading = (item_group) => {
	let item_group_print_heading = item_group;
	let current_item_group = item_group;

	while (current_item_group) {
		const current_item_group_doc = get_item_group(current_item_group);
		if (!current_item_group_doc) {
			break;
		}

		if (current_item_group_doc.is_print_heading) {
			item_group_print_heading = current_item_group;
			break;
		}

		current_item_group = current_item_group_doc.parent_item_group;
	}

	return item_group_print_heading;
};

export const in_item_group = (item_group_item, item_group_filter) => {
	if (!item_group_filter) {
		return true;
	}
	if (!item_group_item && item_group_filter) {
		return false;
	}

	let ig_item = get_item_group(item_group_item);
	let ig_filter = get_item_group(item_group_filter);
	if (ig_item && ig_filter) {
		return (
			ig_item.lft >= ig_filter.lft
			&& ig_item.rgt <= ig_filter.rgt
		);
	} else {
		return item_group_item === item_group_filter;
	}
};

export const get_item_group = (item_group) => {
	return (item_group_list.dataMap || {})[item_group];
};

export const sorted_item_groups = computed(() => {
	return get_sorted_groups(item_group_list.data || [], "item_group");
});

export const active_item_groups = computed(() => {
	let item_groups_with_items = new Set();

	// Item Groups with directly linked items
	for (let item of active_items.value) {
		item_groups_with_items.add(item.item_group);
	}

	// Item Groups with items in child item groups
	for (let item_group of new Set(item_groups_with_items)) {
		let ancestors = get_item_group_ancestors(item_group);
		for (let ancestor of ancestors) {
			item_groups_with_items.add(ancestor);
		}
	}

	return (sorted_item_groups.value || []).filter(d => {
		return (
			d.parent_item_group
			&& item_groups_with_items.has(d.name)
		);
	});
});

const get_item_group_ancestors = (item_group) => {
	let ig = get_item_group(item_group);

	let ancestors = [];
	while (ig?.parent_item_group) {
		ancestors.push(ig.parent_item_group);
		ig = get_item_group(ig.parent_item_group);
	}

	return ancestors;
};

export const get_item_group_descendants = (item_group, include_inactive = false) => {
	let ig = get_item_group(item_group);

	let descendants = [];
	if (ig) {
		let ig_list = include_inactive ? item_group_list.data : sorted_item_groups.value;
		ig_list = ig_list || [];

		descendants = ig_list.filter(d => {
			return (
				d.lft > ig.lft
				&& d.rgt < ig.rgt
			);
		}).map(d => d.name);
	}

	return descendants;
};

// Brand Data
export const brand_list = createListResource({
	doctype: "Brand",
	cache: "Brands",
	url: "portal.sales_portal.api.items.get_brand_list",
	fields: [
		"name",
		"image",
		"thumbnail",
	],
	orderBy: "name",
	pageLength: 99999,
});

export const get_brand = (brand) => {
	return (brand_list.dataMap || {})[brand];
};

export const sorted_brands = computed(() => {
	return get_sorted_groups(brand_list.data || [], "brand");
});

export const active_brands = computed(() => {
	let brands_with_items = new Set();
	for (let item of active_items.value) {
		brands_with_items.add(item.brand);
	}

	return (sorted_brands.value || []).filter(d => brands_with_items.has(d.name));
});

export const get_sorted_groups = (list, fieldname) => {
	if (!["item_group", "brand"].includes(fieldname)) {
		throw "Invalid Fieldname";
	}

	let order = (settings.value[fieldname + "_order"] || []);
	if (order.length && list) {
		return list.toSorted((a, b) => {
			let a_idx = order.find(d => d[fieldname] == a.name)?.idx || 99999;
			let b_idx = order.find(d => d[fieldname] == b.name)?.idx || 99999;
			if (a_idx < b_idx) {
				return -1;
			} else if (a_idx > b_idx) {
				return 1;
			} else {
				return 0;
			}
		});
	} else {
		return list || [];
	}
};

// Price Data
export const standard_prices = createResource({
	url: "portal.sales_portal.api.items.get_item_prices",
	method: "GET",
	cache: "Standard Selling Prices",
});

// Specific Customer Data With Prices
const customer_item_price_resources = reactive({});
export const get_item_prices_resource = (customer) => {
	if (!customer) {
		return standard_prices;
	}

	if (!customer_item_price_resources[customer]) {
		let resource = customer_item_price_resources[customer] = createResource({
			url: "portal.sales_portal.api.items.get_item_prices",
			method: "GET",
			params: {
				customer: customer,
			},
		});

		load_and_track(resource).catch(e => {
			handleRequestError(e, `Error Loading Prices for Customer ${customer}`);
		});
	}

	return customer_item_price_resources[customer];
};

export const are_item_prices_hidden = (customer) => {
	if (settings.value.show_item_prices == "Hide Item Prices") {
		return true;
	} else if (settings.value.show_item_prices == "Show Prices only for Customers") {
		if (!customer) {
			return true;
		}
	}

	if (customer && !settings.value.is_system_user) {
		let customer_data = get_customer(customer);
		if (cint(customer_data?.hide_item_prices_from_customer_portal)) {
			return true;
		}
	}

	return false;
};

// Stock Data
export const item_stock = createResource({
	url: "portal.sales_portal.api.items.get_item_stock_data",
	method: "GET",
});

// Reload Items
export const reload_items_data = () => {
	reload_items();
	reload_item_groups();
	reload_brands();

	load_and_track(item_stock).catch(e => {
		handleRequestError(e, "Error Loading Item Stock");
	});
	load_and_track(standard_prices).catch(e => {
		handleRequestError(e, "Error Loading Standard Prices");
	});
};

/** Keeps stock and prices recent on devices that stay open */
export const setup_stock_and_price_refresh = () => {
	setInterval(refresh_stock_and_prices_if_due, 60 * 1000);
	// Timers stop while a device sleeps
	document.addEventListener("visibilitychange", refresh_stock_and_prices_if_due);
	watch(() => cart.doc?.customer, refresh_stock_and_prices_if_due);
};

const refresh_stock_and_prices_if_due = () => {
	if (document.hidden) {
		return;
	}

	const customer = cart.doc?.customer;
	const prices = customer ? customer_item_price_resources[customer] : standard_prices;

	refresh_if_due(item_stock, STOCK_REFRESH_INTERVAL);
	refresh_if_due(prices, PRICE_REFRESH_INTERVAL);
};

const refresh_if_due = (resource, interval) => {
	if (resource && !resource.loading && Date.now() - resource.last_load >= interval) {
		// Keeps the current data if it fails
		load_and_track(resource).catch(() => {});
	}
};

const load_and_track = (resource) => {
	resource.last_load = Date.now();
	return resource.reload();
};

const reload_items = () => {
	item_list.reload().catch(e => {
		handleRequestError(e, "Error Loading Items");
	});
};

const debounced_reload_items = debounce(reload_items, 1000);

const reload_item_groups = () => {
	item_group_list.reload().catch(e => {
		handleRequestError(e, "Error Loading Item Groups");
	});
};

const debounced_reload_item_groups = debounce(reload_item_groups, 1000);

const reload_brands = () => {
	brand_list.reload().catch(e => {
		handleRequestError(e, "Error Loading Brands");
	});
};

const debounced_reload_brands = debounce(reload_brands, 1000);

export const setup_item_data_realtime = () => {
	on_doctype_list_update($socket, "Item", (name) => {
		if (!item_list.list.loading) {
			debounced_reload_items();
		}
	});

	on_doctype_list_update($socket, "Item Group", (name) => {
		if (!item_group_list.list.loading) {
			debounced_reload_item_groups();
		}
	});

	on_doctype_list_update($socket, "Brand", (name) => {
		if (!brand_list.list.loading) {
			debounced_reload_brands();
		}
	});
};
