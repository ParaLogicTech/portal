<template>
	<Badge :label="status_label" :theme="status_theme" :class="['align-middle', text_class]"/>
</template>

<script>
import {Badge} from "frappe-ui";

export default {
	name: "OrderStatusBadge",

	components: {Badge},

	props: {
		doc: {
			type: Object,
			required: true,
		},
		loading: Boolean,
	},

	computed: {
		// One shade darker than the badge's own text
		text_class() {
			return {
				blue: "!text-ink-blue-8",
				green: "!text-ink-green-8",
				amber: "!text-ink-amber-8",
				gray: "!text-ink-gray-7",
			}[this.status_theme];
		},

		status_label() {
			if (this.loading) {
				return "Loading";
			} else {
				if (this.doc.docstatus == 0) {
					return "To Receive";
				} else if (this.doc.docstatus == 2) {
					return "Cancelled";
				} else if (this.doc.status == "Closed") {
					return "Closed";
				} else if (this.doc.delivery_status == "Delivered") {
					return "Delivered";
				} else {
					return "To Deliver";
				}
			}
		},

		status_theme() {
			if (this.status_label == "To Receive") {
				return "blue";
			} else if (["Closed", "Delivered"].includes(this.status_label)) {
				return "green";
			} else if (this.status_label == "To Deliver") {
				return "amber";
			} else {
				return "gray";
			}
		},
	},
};
</script>
