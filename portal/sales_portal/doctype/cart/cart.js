{% include 'erpnext/selling/sales_common.js' %}

erpnext.selling.CartController = class CartController extends erpnext.selling.SellingController {
	setup() {
		super.setup();

		this.frm.custom_make_buttons = {
			"Sales Order": "Sales Order",
			"Sales Invoice": "Sales Invoice",
		};

		this.setup_queries();
	}

	refresh(doc, dt, dn) {
		super.refresh(doc, dt, dn);
		this.setup_buttons();
	}

	setup_buttons() {
		if (this.frm.doc.docstatus == 0) {
			this.add_get_latest_price_button();
		}

		if (
			this.frm.doc.docstatus == 1
			&& !this.frm.doc.__onload?.has_active_sales_order
			&& frappe.model.can_create("Sales Order")
		) {
			this.frm.add_custom_button(__("Sales Order"), () => this.make_sales_order(), __("Create"));
			this.frm.page.set_inner_btn_group_as_primary(__("Create"));
		}
	}

	make_sales_order() {
		frappe.model.open_mapped_doc({
			method: "portal.sales_portal.doctype.cart.cart.make_sales_order",
			frm: this.frm,
		});
	}
};

cur_frm.script_manager.make(erpnext.selling.CartController);
