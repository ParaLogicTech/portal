<template>
	<div class="flex flex-col h-full">
		<!-- Title -->
		<div class="flex flex-none justify-between top-bar-height controls-bg px-3 py-1 border-b border-gray-400 relative z-[4]">
			<div class="flex items-center">
				<AppLogo/>
				<h1 class="text-xl font-semibold">Item List</h1>
			</div>

			<GridListSelector v-model="view_type" @update:modelValue="handle_view_type_change" />
		</div>

		<!-- Scrolls 1px under what's above it, since rounding at some display scales shows items above the group heading -->
		<div class="flex flex-col h-full min-h-0 -mt-px" :class="{'overflow-y-scroll': is_mobile}">
			<ItemFilters
				:filters="filters"
				class="flex-none !pt-[9px] border-b border-gray-400 shadow-sm relative z-[3]"
				ref="item_filters"
			/>

			<ItemGridList
				:items="filtered_items"
				:cart_doc="model"
				:loading="item_list.list.loading"
				:has_data="item_list.data?.length > 0"
				:show_groups="show_groups"
				:group_field="group_field"
				:group_page_length="group_page_length"
				:matches="fuzzy_matches"
				:view_type="view_type"
				:scrollable="!is_mobile"
				class="h-full -mt-px"
				@item-selected="this.handle_item_selected"
				@item-group-selected="this.handle_item_group_selected"
				@qty-changed="this.handle_qty_change"
				ref="items"
			/>
		</div>
	</div>
</template>

<script>
import AppLogo from "@/components/Utils/AppLogo.vue";
import ItemGridList from "@/components/Item/ItemGridList.vue";
import ItemFilters from "@/components/Item/ItemFilters.vue";
import {item_list, active_items, in_item_group, get_item_group_descendants} from "@/data/items";
import FuzzySearch from "@/mixins/FuzzySearch";
import GridListSelector from "@/components/GridList/GridListSelector.vue";
import CartController from "@/mixins/CartController";
import {settings} from "@/data/settings";
import {is_mobile} from "@/utils/responsive";

export default {
	name: "ItemListView",

	components: {
		AppLogo,
		GridListSelector,
		ItemFilters,
		ItemGridList,
	},

	mixins: [FuzzySearch, CartController],

	data() {
		let view_type = localStorage.getItem("item_list_view_type");
		if (view_type && !["List View", "Grid View"].includes(view_type)) {
			view_type = null;
		}

		if (!view_type && !settings.value.is_system_user) {
			view_type = settings.value.customer_item_list_view_type;
		}
		if (!view_type) {
			view_type = settings.value.default_item_list_view_type;
		}
		if (!view_type) {
			view_type = "Grid View";
		}

		return {
			filters: {
				txt: null,
				item_group: null,
				item_sub_group: null,
				brand: null,
			},
			item_list: item_list,
			fuzzy_search_keys: ["item_name", "name"],
			view_type: view_type,
			query_params: {
				"item-group": this.set_item_group_filter,
				"brand": this.set_brand_filter,
				"txt": "txt",
				"sub-group": this.set_item_sub_group,
			},
		};
	},

	computed: {
		filtered_items() {
			let items = this.fuzzy_filtered_items;

			if (this.filters.brand?.value) {
				items = items.filter(d => d.brand === this.filters.brand.value);
			}

			if (this.filters.item_group?.value) {
				items = items.filter(d => in_item_group(d.item_group, this.filters.item_group.value));
			}

			if (this.filters.item_sub_group?.value) {
				items = items.filter(d => in_item_group(d.item_group, this.filters.item_sub_group.value));
			}

			return items;
		},

		group_page_length() {
			if (this.filters_applied) {
				return 0;
			} else {
				return 10;
			}
		},

		show_groups() {
			let hide_groups = (
				this.clean_txt
				|| (this.filters.item_group && (this.filters.item_sub_group || !this.has_sub_item_groups) && this.filters.brand)
			);
			return !hide_groups;
		},

		group_field() {
			if (this.filters.item_group && (this.filters.item_sub_group || !this.has_sub_item_groups)) {
				return "brand";
			} else {
				if (!this.filters.item_group && !this.filters.brand) {
					return "item_group_heading";
				} else {
					return "item_group";
				}
			}
		},

		has_sub_item_groups() {
			if (this.filters.item_group?.value) {
				let active_descendants = get_item_group_descendants(this.filters.item_group.value);
				if (active_descendants.length) {
					return true;
				}
			}
			return false;
		},

		list_data() {
			return active_items.value || [];
		},

		is_mobile() {
			return is_mobile.value;
		},
	},

	methods: {
		async refresh_view() {
			this.refresh_cart_model();
			return this.$nextTick(() => {
				this.$refs.items?.refresh_view();
			});
		},

		handle_item_selected(item, open_cart) {
			this.$emit("item-selected", item, open_cart);
		},

		handle_qty_change(item, qty, uom) {
			this.$emit("qty-changed", item, qty, uom);
		},

		handle_view_type_change() {
			this.refresh_view();
			localStorage.setItem("item_list_view_type", this.view_type);
		},

		parse_query_params() {
			for (let [param, setter] of Object.entries(this.query_params)) {
				let value = this.$route.query?.[param] || null;
				if (typeof setter == "function") {
					setter(value);
				} else {
					this.filters[setter] = value;
				}
			}
		},

		set_query_params() {
			this.$router.push({
				name: "ItemListView",
				query: {
					"item-group": this.filters.item_group?.value || undefined,
					"brand": this.filters.brand?.value || undefined,
					"sub-group": this.filters.item_sub_group?.value || undefined,
				},
			});
		},

		handle_item_group_selected(item_group) {
			if (item_group) {
				this.set_item_group_filter(item_group);
			}
		},

		set_item_group_filter(value) {
			if (value) {
				this.filters.item_group = {label: value, value: value};
			} else {
				this.filters.item_group = null;
			}
		},

		set_item_sub_group(value) {
			if (value) {
				this.filters.item_sub_group = {label: value, value: value};
			} else {
				this.filters.item_sub_group = null;
			}
		},

		set_brand_filter(value) {
			if (value) {
				this.filters.brand = {label: value, value: value};
			} else {
				this.filters.brand = null;
			}
		},
	},

	activated() {
		this.parse_query_params();
	},

	watch: {
		filters: {
			deep: true,
			handler() {
				this.set_query_params();
			},
		},
		"$route.query": {
			deep: true,
			handler() {
				if (this.$route.name == "ItemListView") {
					this.parse_query_params();
				}
			},
		},
	},
};
</script>
