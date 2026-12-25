<template>
	<div class="flex justify-between items-center">
		<div class="flex items-center">
			<AppLogo v-if="show_logo"/>
			<ShoppingBag v-else class="inline h-[18px] mr-0.5" stroke-width="1.8px"/>

			<h1 class="text-xl font-semibold">
				Order Cart
			</h1>

			<Badge
				v-if="show_items_count"
				:label="items_count"
				:theme="items_count ? 'green' : 'gray'"
				class="ml-1.5 !font-semibold"
				:class="items_count ? '!text-ink-green-8' : '!text-ink-gray-7'"
			/>
		</div>

		<div class="flex items-center gap-1.5">
			<Transition name="loading-fade" type="transition">
				<Spinner class="w-4" v-if="cart.loading" />
			</Transition>

			<Dropdown :options="menu_options" align="end">
				<Button
					variant="ghost"
					theme="gray"
					size="sm"
					label="Cart Menu"
					class="!w-[26px]"
				>
					<template #icon>
						<Ellipsis class="w-[18px]" stroke-width="2.5px"/>
					</template>
				</Button>
			</Dropdown>
		</div>

		<Dialog
			v-model="clear_cart_dialog"
			title="Confirm Clear Cart"
			message="Are you sure you want to clear all items from the cart?"
			size="xl"
			:actions="[
				{
					label: 'Confirm',
					variant: 'solid',
					class: 'font-medium',
					theme: 'red',
					onClick: () => this.clear_cart(),
				},
			]"
		/>
	</div>
</template>

<script>
import AppLogo from "@/components/Utils/AppLogo.vue";
import {cart, toggle_change_cart_customer} from "@/data/cart";
import {ShoppingBag, Ellipsis, Trash2, RefreshCw, UserRoundPen} from "lucide-vue-next";
import {Badge, Button, Dropdown} from "frappe-ui";

export default {
	name: "CartHeader",

	props: {
		show_logo: Boolean,
	},

	components: {AppLogo, Badge, Button, Dropdown, ShoppingBag, Ellipsis},

	data() {
		return {
			cart: cart,
			clear_cart_dialog: false,
		};
	},

	methods: {
		clear_cart() {
			this.$emit("clear-cart");
			this.clear_cart_dialog = false;
		},

		reload_cart() {
			this.$emit("reload-cart");
		},

		change_cart_customer() {
			toggle_change_cart_customer(true);
		},
	},

	computed: {
		menu_options() {
			return [
				{label: "Reload Cart", icon: RefreshCw, onClick: () => this.reload_cart()},
				{label: "Change Customer", icon: UserRoundPen, onClick: () => this.change_cart_customer()},
				{
					label: "Clear Cart",
					icon: Trash2,
					theme: "red",
					condition: () => this.items_count > 0,
					onClick: () => this.clear_cart_dialog = true,
				},
			];
		},

		show_items_count() {
			return !!cart.doc;
		},

		items_count() {
			return cart.doc?.items?.length || 0;
		},
	},
};
</script>
