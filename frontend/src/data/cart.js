import {computed, reactive, ref} from "vue";
import {createResource} from "frappe-ui";
import {createAlert, handleRequestError} from "@/utils/alerts";
import {subscribe_doc, unsubscribe_doc} from "@/socket";
import {settings} from "@/data/settings";

const _selected_customer = ref(null);
export const _customer_selection_dialog = ref(false);
export const _change_cart_customer_dialog = ref(false);

export const cart = reactive({
	doc: null,
	addresses: [],
	contacts: [],

	get loading() {
		return cart_queue.running;
	},

	get promise() {
		return cart_queue.promise || new Promise((resolve) => resolve());
	},

	get customer() {
		return this.doc?.customer || _selected_customer.value;
	},

	get selected_customer() {
		return _selected_customer.value || this.customer;
	},

	get cart_id() {
		return this.doc?.name;
	},

	get modified() {
		return this.doc?.modified;
	},

	get currency() {
		return this.doc?.currency;
	},

	set_customer(customer, update_selected_customer = false) {
		customer = customer || null;

		if (this.customer == customer) {
			return;
		}

		if (update_selected_customer) {
			_selected_customer.value = customer;
		}

		return cart_queue.add("set_customer", {
			customer: customer,
		}).finally(() => {
			_selected_customer.value = this.doc?.customer || null;
		});
	},

	change_cart_customer(customer, update_selected_customer = false) {
		if (!this.cart_id || !customer || this.customer == customer) {
			return;
		}

		if (update_selected_customer) {
			_selected_customer.value = customer;
		}

		return cart_queue.add("change_cart_customer", {
			customer: customer,
			cart_id: this.cart_id,
		}).finally(() => {
			_selected_customer.value = this.doc?.customer || null;
		});
	},

	reload_cart_if_stale(seconds) {
		if (!this.last_reload) {
			return this.reload_cart();
		}

		let now = moment();
		let last_reload = moment(this.last_reload);
		let diff = now.diff(last_reload, "milliseconds") / 1000;

		if (diff > seconds) {
			return this.reload_cart();
		}
	},

	reload_cart() {
		if (!this.customer && !this.cart_id) {
			return;
		}

		return cart_queue.add("get_cart", {
			customer: this.customer,
			cart_id: this.cart_id,
		});
	},

	update_item_qty(item_code, qty, uom = null, row_id = null) {
		validate_customer_or_cart_selected();
		if (!item_code || qty == null) {
			throw "item_code or qty not provided";
		}

		return cart_queue.add("update_item_qty", {
			item_code: item_code,
			qty: qty,
			uom: uom,
			cart_id: this.cart_id,
			customer: this.customer,
			row_id: row_id,
		});
	},

	update_item_value(item_code, fieldname, value, row_id = null) {
		validate_customer_or_cart_selected();
		if (!item_code || !fieldname) {
			throw "item_code or fieldname not provided";
		}

		return cart_queue.add("update_item_value", {
			item_code: item_code,
			fieldname: fieldname,
			value: value,
			cart_id: this.cart_id,
			customer: this.customer,
			row_id: row_id,
		});
	},

	update_cart_value(fieldname, value) {
		validate_customer_or_cart_selected();
		if (!fieldname) {
			throw "fieldname not provided";
		}

		return cart_queue.add("update_cart_value", {
			fieldname: fieldname,
			value: value,
			cart_id: this.cart_id,
			customer: this.customer,
		});
	},

	clear_cart() {
		validate_customer_or_cart_selected();
		return cart_queue.add("clear_cart", {
			cart_id: this.cart_id,
			customer: this.customer,
		});
	},

	reorder_items(sales_order) {
		validate_customer_or_cart_selected();
		if (!sales_order) {
			throw "sales_order not provided";
		}

		return cart_queue.add("reorder_items", {
			sales_order: sales_order,
			cart_id: this.cart_id,
			customer: this.customer,
		});
	},

	place_order() {
		validate_customer_or_cart_selected();
		return cart_queue.add("place_order", {
			cart_id: this.cart_id,
			customer: this.customer,
		});
	},

	can_edit_qty(row) {
		if (!row || !row.item_code) {
			return false;
		}
		if (row.doctype != "Cart Item") {
			return false;
		}

		return !this.is_pricing_rule_free_item(row);
	},

	can_edit_rate(row) {
		if (!row || !row.item_code) {
			return false;
		}
		if (row.doctype != "Cart Item") {
			return false;
		}

		if (row.is_free_item) {
			return false;
		}

		return !!settings.value.is_system_user;
	},

	// Not for mix and match, which makes rows that were added to the cart free
	is_pricing_rule_free_item(row) {
		return !!(row.is_free_item && row.pricing_rules && !row.mix_and_match);
	},

	has_item(item_code) {
		return this.get_rows_by_item(item_code).some(row => !this.is_pricing_rule_free_item(row));
	},

	get_row_by_item(item_code, is_free_item) {
		let rows = this.get_rows_by_item(item_code);

		let filtered_rows = rows;
		if (is_free_item != null) {
			filtered_rows = rows.filter(row => cint(row.is_free_item) == cint(is_free_item));
		}

		let priority_rows = filtered_rows.filter(row => !row.is_free_item);
		if (priority_rows.length) {
			return priority_rows[0];
		} else {
			return filtered_rows[0];
		}
	},

	get_rows_by_item(item_code) {
		return (this.doc?.items || []).filter(row => row.item_code === item_code);
	},

	/** Puts the changes that aren't saved yet in the doc, which the server sent without them */
	apply_pending_changes(doc) {
		for (let {action, params} of cart_queue.pending_actions) {
			let is_same_cart = params.cart_id ? params.cart_id == doc.name : params.customer == doc.customer;
			if (!is_same_cart) {
				continue;
			}

			if (action == "update_cart_value") {
				doc[params.fieldname] = params.value;
				continue;
			}

			let row = this.get_editable_row(doc, params.item_code, params.row_id);
			if (row && action == "update_item_qty") {
				row.qty = flt(params.qty);
				row.uom = params.uom || row.uom;
			} else if (row && action == "update_item_value") {
				row[params.fieldname] = params.value;
			}
		}

		return doc;
	},

	// Same row as the server's Cart.get_item_row
	get_editable_row(doc, item_code, row_id = null) {
		let rows = (doc?.items || []).filter(row => row.item_code === item_code && !this.is_pricing_rule_free_item(row));
		return rows.find(row => row_id && row.name == row_id) || rows.find(row => !row.is_free_item) || rows[0];
	},

	/** An item's quantity and UOM while it's waiting to be added to the cart */
	get_pending_item(item_code) {
		let actions = cart_queue.pending_actions.filter(a => (
			a.action == "update_item_qty" && a.params.item_code == item_code
		));
		return actions.pop()?.params;
	},

	items_in_queue: computed(() => {
		return cart_queue.pending_actions
			.map(a => a?.params?.item_code)
			.filter(d => d);
	}),

	customer_or_cart_selected() {
		return cart.cart_id || cart.customer;
	},
});

export const cart_queue = reactive({
	running: false,
	promise: new Promise((resolve) => resolve()),

	running_action: null,
	queued_actions: [],
	queued_get_cart: null,
	queued_place_order: null,

	pending_actions: computed(() => {
		return [
			cart_queue.running_action,
			...cart_queue.queued_actions,
			cart_queue.queued_get_cart,
			cart_queue.queued_place_order,
		].filter(d => d);
	}),

	add(action, params) {
		// Update existing action instead of adding a new one if possible
		let existing_promise = action_settings[action]?.update_existing_action?.(params);
		if (existing_promise) {
			return existing_promise;
		}

		// Prepare Action Object
		let action_obj = {
			action: action,
			params: params,
		};

		let promise = new Promise((resolve, reject) => {
			action_obj.resolve = resolve;
			action_obj.reject = reject;
		});

		action_obj.promise = promise;

		// Validate before queuing
		let validation_message = action_settings[action]?.validate_queue?.(params);
		if (validation_message) {
			action_obj.reject(validation_message);
			return promise;
		}

		// Add to queue
		if (["set_customer", "change_cart_customer", "get_cart"].includes(action)) {
			this.queued_get_cart = action_obj;
		} else if (action == "place_order") {
			this.queued_place_order = action_obj;
		} else {
			this.queued_actions.push(action_obj);
		}

		// Run the queue if not already running
		this.promise.finally(() => {
			if (this.pending_actions.length && !this.running) {
				this.promise = this.run();
			}
		});

		return promise;
	},

	async run() {
		this.running = true;

		// Changes go first, so that a cart loads and an order is placed with the ones added meanwhile
		while (this.running) {
			if (this.queued_actions.length) {
				await this.run_action(this.queued_actions.shift());
			} else if (this.queued_get_cart) {
				let action_obj = this.queued_get_cart;
				this.queued_get_cart = null;

				if (action_obj.params.customer || action_obj.params.cart_id) {
					await this.run_action(action_obj);
				} else {
					update_cart_data(null);
					action_obj.resolve();
				}
			} else if (this.queued_place_order) {
				let action_obj = this.queued_place_order;
				this.queued_place_order = null;
				await this.run_action(action_obj);
			} else {
				this.running = false;
			}
		}
	},

	async run_action(action_obj) {
		try {
			this.running_action = action_obj;

			let resource = action_settings[action_obj.action]?.resource;
			if (!resource) {
				throw new Error("Invalid action");
			}

			let data = await resource.fetch(action_obj.params);
			update_cart_data(data);
			action_obj.resolve(data);
		} catch (e) {
			action_obj.reject(e);
			handleRequestError(e, "Error Updating Cart");
		} finally {
			this.running_action = null;
		}
	},
});

const update_cart_data = (data) => {
	let previous_doc = cart.doc;

	cart.doc = data?.doc;
	cart.addresses = data?.addresses || [];
	cart.contacts = data?.contacts || [];

	cart.last_reload = moment();

	if (!cart.doc) {
		_selected_customer.value = null;
		localStorage.removeItem("last_selected_customer");
	} else if (cart.doc.customer) {
		_selected_customer.value = cart.doc.customer;
		localStorage.setItem("last_selected_customer", cart.doc.customer);
	}

	subscribe_cart_doc(cart.doc, previous_doc);
	subscribe_customer_doc(cart.doc, previous_doc);
};

export const setup_cart_realtime = () => {
	$socket.on("doc_update", handle_cart_update);
	$socket.on("portal_doc_update", handle_cart_update);

	$socket.on("cart_available", (data) => {
		// Ignore if cart id is already set or customer does not match selected customer
		if (cart.cart_id || data.customer !== cart.customer) {
			return;
		}

		// Do not reload if queue is running
		if (cart_queue.running) {
			return;
		}

		// Ignore if not available to user
		if (
			(data.is_customer_cart && settings.value.is_system_user)
			|| !data.is_customer_cart && !settings.value.is_system_user
		) {
			return;
		}

		cart.reload_cart();
	});
};

const handle_cart_update = (data) => {
	// Do not reload if queue is running
	if (cart_queue.running) {
		return;
	}

	// Ignore if cart id is not the same
	if (!cart.cart_id || data.doctype != "Cart" || data.name != cart.cart_id) {
		return;
	}

	// Do not reload if we have the same version
	if (data.modified == cart.doc?.modified) {
		return;
	}

	cart.reload_cart();
};

const subscribe_cart_doc = (new_doc, previous_doc) => {
	// Unsubscribe if cart changed
	if (previous_doc?.name && previous_doc.name != new_doc?.name) {
		unsubscribe_doc($socket, "Cart", previous_doc.name);
	}

	// Subscribe to new cart
	if (new_doc?.name) {
		subscribe_doc($socket, "Cart", new_doc.name);
	}
};

const subscribe_customer_doc = (new_doc, previous_doc) => {
	// Unsubscribe if customer changed
	if (previous_doc?.customer && previous_doc.customer != new_doc?.customer) {
		unsubscribe_doc($socket, "Customer", previous_doc.customer);
	}

	// Subscribe to new cart
	if (new_doc?.customer) {
		subscribe_doc($socket, "Customer", new_doc.customer);
	}
};

const validate_cart_id_or_customer = (params) => {
	if (!params.cart_id && !params.customer) {
		return "Cart ID or Customer not provided";
	}
};

export const validate_customer_or_cart_selected = () => {
	if (!cart.customer_or_cart_selected()) {
		throw "Cart ID or Customer not selected";
	}
};

export const alert_select_customer = (show_customer_selection) => {
	createAlert({"title": "Please Select Customer First", "variant": "warning"});
	if (show_customer_selection) {
		setTimeout(() => toggle_customer_selection(true), 150);
	}
};

export const toggle_customer_selection = (val) => {
	_customer_selection_dialog.value = val ?? !_customer_selection_dialog.value;
};

export const toggle_change_cart_customer = (val) => {
	_change_cart_customer_dialog.value = val ?? !_change_cart_customer_dialog.value;
};

const get_cart_resource = createResource({
	url: "portal.sales_portal.api.cart.get_cart",
	method: "GET",
	makeParams({customer, cart_id}) {
		let params = {};

		if (customer) {
			params.customer = customer;
		}
		if (cart_id) {
			params.cart_id = cart_id;
		}

		return params;
	},
	validate(params) {
		validate_cart_id_or_customer(params);
	},
});

const change_cart_customer_resource = createResource({
	url: "portal.sales_portal.api.cart.change_cart_customer",
	method: "POST",
	makeParams({customer, cart_id}) {
		let params = {};

		if (customer) {
			params.customer = customer;
		}
		if (cart_id) {
			params.cart_id = cart_id;
		}

		return params;
	},
	validate(params) {
		if (!params.cart_id) {
			return "Cart ID not provided";
		}
		if (!params.customer) {
			return "Customer not provided";
		}
		validate_cart_id_or_customer(params);
	},
});

const update_item_qty_resource = createResource({
	url: "portal.sales_portal.api.cart.update_item_qty",
	method: "POST",
	makeParams({item_code, qty, uom, customer, cart_id, row_id}) {
		let params = {
			item_code: item_code,
			qty: qty,
			uom: uom,
		};

		if (customer) {
			params.customer = customer;
		}
		if (cart_id) {
			params.cart_id = cart_id;
		}
		if (row_id) {
			params.row_id = row_id;
		}

		return params;
	},
	validate(params) {
		validate_cart_id_or_customer(params);
		if (!params.item_code) {
			return "Item Code is required";
		}
	},
});

const update_cart_value_resource = createResource({
	url: "portal.sales_portal.api.cart.update_cart_value",
	method: "POST",
	makeParams({fieldname, value, customer, cart_id}) {
		let params = {
			fieldname: fieldname,
			value: value,
		};

		if (customer) {
			params.customer = customer;
		}
		if (cart_id) {
			params.cart_id = cart_id;
		}

		return params;
	},
	validate(params) {
		validate_cart_id_or_customer(params);
		if (!params.fieldname) {
			return "Fieldname is required";
		}
	},
});

const update_item_value_resource = createResource({
	url: "portal.sales_portal.api.cart.update_item_value",
	method: "POST",
	makeParams({item_code, fieldname, value, customer, cart_id, row_id}) {
		let params = {
			item_code: item_code,
			fieldname: fieldname,
			value: value,
		};

		if (customer) {
			params.customer = customer;
		}
		if (cart_id) {
			params.cart_id = cart_id;
		}
		if (row_id) {
			params.row_id = row_id;
		}

		return params;
	},
	validate(params) {
		validate_cart_id_or_customer(params);
		if (!params.item_code) {
			return "Item Code is required";
		}
		if (!params.fieldname) {
			return "Fieldname is required";
		}
	},
});

const clear_cart_resource = createResource({
	url: "portal.sales_portal.api.cart.clear_cart",
	method: "POST",
	makeParams({customer, cart_id}) {
		let params = {};

		if (customer) {
			params.customer = customer;
		}
		if (cart_id) {
			params.cart_id = cart_id;
		}

		return params;
	},
	validate(params) {
		validate_cart_id_or_customer(params);
	},
	onSuccess() {
		// The cart still has its items until the response is applied
		let no_of_items = cart.doc?.items?.length || 0;
		createAlert({
			"title": "Order Cart Cleared",
			"message": `${no_of_items} ${no_of_items == 1 ? "item" : "items"} cleared`,
			"variant": "info",
		});
	},
});

const place_order_resource = createResource({
	url: "portal.sales_portal.api.cart.place_order",
	method: "POST",
	makeParams({customer, cart_id}) {
		let params = {};

		if (customer) {
			params.customer = customer;
		}
		if (cart_id) {
			params.cart_id = cart_id;
		}

		return params;
	},
	validate(params) {
		validate_cart_id_or_customer(params);
	},
	onSuccess(data) {
		createAlert({"title": "Order Placed", "message": `Order ${format_order_no(data.sales_order)} placed successfully`, "variant": "success"});
	},
});

const reorder_items_resource = createResource({
	url: "portal.sales_portal.api.cart.reorder_items",
	method: "POST",
	makeParams({sales_order, customer, cart_id}) {
		let params = {
			sales_order: sales_order,
		};

		if (customer) {
			params.customer = customer;
		}
		if (cart_id) {
			params.cart_id = cart_id;
		}

		return params;
	},
	validate(params) {
		validate_cart_id_or_customer(params);
		if (!params.sales_order) {
			return "Sales Order # is required";
		}
	},
	onSuccess(data) {
		if (cint(data.no_of_items_added) > 0) {
			createAlert({
				"title": "Reordered Items",
				"message": `<b>${data.no_of_items_added}</b> Items added to cart from Order ${format_order_no(data.sales_order)}`,
				"variant": "success",
			});
		}

		if (data.unavailable_items.length) {
			createAlert({
				"title": "Items Not Available",
				"message": `Not added from Order ${format_order_no(data.sales_order)}: <b>${data.unavailable_items.join(", ")}</b>`,
				"variant": "warning",
				"timeout": 10,
			});
		} else if (!cint(data.no_of_items_added)) {
			createAlert({
				"title": "Items Already Added",
				"message": `All Items from Order ${format_order_no(data.sales_order)} are already added to cart`,
				"variant": "info",
			});
		}
	},
});

/** Keeps an order number from breaking at its hyphens */
const format_order_no = (sales_order) => `<b class="whitespace-nowrap">${sales_order}</b>`;

const action_settings = {
	"get_cart": {
		resource: get_cart_resource,
		update_existing_action(params) {
			if (cart_queue.queued_get_cart) {
				cart_queue.queued_get_cart.action = "get_cart";
				cart_queue.queued_get_cart.params.customer = params.customer;
				cart_queue.queued_get_cart.params.cart_id = params.cart_id;
				return cart_queue.queued_get_cart.promise;
			}
		},
	},
	"set_customer": {
		resource: get_cart_resource,
		update_existing_action(params) {
			if (cart_queue.queued_get_cart) {
				cart_queue.queued_get_cart.action = "set_customer";
				cart_queue.queued_get_cart.params.customer = params.customer;
				delete cart_queue.queued_get_cart.params.cart_id;
				return cart_queue.queued_get_cart.promise;
			}
		},
		validate_queue() {
			if (cart_queue.queued_place_order) {
				return "Cannot change customer while placing order";
			}
		},
	},
	"change_cart_customer": {
		resource: change_cart_customer_resource,
		update_existing_action(params) {
			if (cart_queue.queued_get_cart) {
				cart_queue.queued_get_cart.action = "change_cart_customer";
				cart_queue.queued_get_cart.params.customer = params.customer;
				cart_queue.queued_get_cart.params.cart_id = params.cart_id;
				return cart_queue.queued_get_cart.promise;
			}
		},
		validate_queue() {
			if (cart_queue.queued_place_order) {
				return "Cannot change customer while placing order";
			}
		},
	},
	"update_item_qty": {
		resource: update_item_qty_resource,
		update_existing_action(params) {
			let existing_action = cart_queue.queued_actions.find(q => (
				q.action == "update_item_qty"
				&& q.params.item_code == params.item_code
				&& q.params.customer == params.customer
				&& q.params.cart_id == params.cart_id
				&& cstr(q.params.row_id) == cstr(params.row_id)
			));

			if (existing_action) {
				existing_action.params.qty = params.qty;
				existing_action.params.uom = params.uom;
				return existing_action.promise;
			}
		},
	},
	"update_cart_value": {
		resource: update_cart_value_resource,
		update_existing_action(params) {
			let existing_action = cart_queue.queued_actions.find(q => (
				q.action == "update_cart_value"
				&& q.params.fieldname == params.fieldname
				&& q.params.customer == params.customer
				&& q.params.cart_id == params.cart_id
			));

			if (existing_action) {
				existing_action.params.value = params.value;
				return existing_action.promise;
			}
		},
	},
	"update_item_value": {
		resource: update_item_value_resource,
		update_existing_action(params) {
			let existing_action = cart_queue.queued_actions.find(q => (
				q.action == "update_item_value"
				&& q.params.item_code == params.item_code
				&& q.params.fieldname == params.fieldname
				&& q.params.customer == params.customer
				&& q.params.cart_id == params.cart_id
				&& cstr(q.params.row_id) == cstr(params.row_id)
			));

			if (existing_action) {
				existing_action.params.value = params.value;
				return existing_action.promise;
			}
		},
	},
	"place_order": {
		resource: place_order_resource,
		update_existing_action() {
			if (cart_queue.queued_place_order) {
				return cart_queue.queued_place_order.promise;
			}
		},
		validate_queue() {
			if (
				cart_queue.queued_get_cart
				&& cart_queue.queued_get_cart.params.customer
				&& cart_queue.queued_get_cart.params.customer != cart.doc?.customer
			) {
				return "Cannot place order while changing customer";
			}
		},
	},
	"clear_cart": {
		resource: clear_cart_resource,
		update_existing_action(params) {
			let existing_action = cart_queue.queued_actions.find(q => (
				q.action == "clear_cart"
				&& q.params.customer == params.customer
				&& q.params.cart_id == params.cart_id
			));
			if (existing_action) {
				return existing_action.promise;
			}
		},
	},
	"reorder_items": {
		resource: reorder_items_resource,
		update_existing_action(params) {
			let existing_action = cart_queue.queued_actions.find(q => (
				q.action == "reorder_items"
				&& q.params.sales_order == params.sales_order
				&& q.params.customer == params.customer
				&& q.params.cart_id == params.cart_id
			));
			if (existing_action) {
				return existing_action.promise;
			}
		},
	},
};
