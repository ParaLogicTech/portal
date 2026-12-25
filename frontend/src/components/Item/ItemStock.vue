<template>
	<div>
		<Skeleton v-if="show_availability && is_first_load" class="h-[18px] w-14 rounded-sm"/>
		<div
			class="rounded-sm py-0.5 px-1"
			:class="classes"
			v-else-if="show_availability"
		>
			{{ text }}
		</div>
	</div>
</template>

<script>
import {Skeleton} from "frappe-ui";
import {item_stock} from "@/data/items";
import {settings} from "@/data/settings";

export default {
	name: "ItemStock",

	components: {Skeleton},

	props: {
		item: {
			type: Object,
			required: true,
		},
	},

	computed: {
		is_first_load() {
			return item_stock.loading && !item_stock.data;
		},

		text() {
			if (!item_stock.fetched) {
				return "";
			}

			if (this.stock_data?.is_available || !this.item.is_stock_item) {
				if (this.show_qty) {
					return `Available: ${format_number(this.stock_data?.available_qty, null, 1)} ${this.stock_data?.uom || ""}`;
				} else {
					return "Available";
				}
			} else {
				return "Out of Stock";
			}
		},

		classes() {
			if (item_stock.fetched) {
				if (!this.item.is_stock_item) {
					return ["text-blue-700", "bg-blue-200"];
				} else if (this.stock_data?.is_available) {
					return ["text-green-800", "bg-green-200"];
				} else {
					return ["text-red-800", "bg-red-200"];
				}
			} else {
				return [];
			}
		},

		show_qty() {
			return (
				settings.value.show_stock_availability == "Show Availability with Qty"
				&& this.show_availability
				&& this.item.is_stock_item
			);
		},

		show_availability() {
			return settings.value.show_stock_availability != "Hide Stock Availability";
		},

		stock_data() {
			if (!item_stock.data) {
				return null;
			}

			return item_stock.data[this.item.name];
		},
	},
};
</script>
