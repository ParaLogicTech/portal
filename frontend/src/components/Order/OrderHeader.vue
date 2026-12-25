<template>
	<div class="flex justify-between items-center">
		<!-- Left side headings -->
		<div class="flex items-center">
			<AppLogo/>

			<h1 class="hidden sm:block text-xl font-semibold mr-1.5">
				Sales Order
			</h1>

			<h2 class="text-lg font-normal whitespace-nowrap">
				{{ name }}
			</h2>

			<OrderStatusBadge
				:doc="doc"
				:loading="loading"
				class="ml-2"
			/>
		</div>

		<!-- Right side buttons -->
		<div class="flex items-center gap-1">
			<!-- Loader -->
			<Transition name="loading-fade" type="transition">
				<Spinner class="w-4" v-if="loading" />
			</Transition>

			<!-- Tablet / Desktop Icons -->
			<div class="hidden sm:flex gap-1">
				<Button
					variant="ghost"
					theme="gray"
					size="sm"
					label="Reorder"
					title="Reorder"
					@click="show_reorder_dialog()"
				>
					<template #icon>
						<ListRestart class="w-[20px]" stroke-width="1.35px" />
					</template>
				</Button>

				<Button
					variant="ghost"
					theme="gray"
					size="sm"
					label="Print"
					title="Print"
					:href="print_link"
				>
					<template #icon>
						<Printer class="w-[18px]" stroke-width="1.35px" />
					</template>
				</Button>

				<Button
					variant="ghost"
					theme="gray"
					size="sm"
					label="Email"
					title="Email"
					@click="show_email_dialog()"
				>
					<template #icon>
						<Mail class="w-[18px]" stroke-width="1.35px" />
					</template>
				</Button>
			</div>

			<!-- Ellipsis menu -->
			<Dropdown :options="menu_options" align="end">
				<Button
					variant="ghost"
					theme="gray"
					size="sm"
					label="Order Menu"
					class="!w-[26px]"
				>
					<template #icon>
						<Ellipsis class="w-[18px]" stroke-width="2.5px"/>
					</template>
				</Button>
			</Dropdown>
		</div>

		<EmailDialog
			v-model="email_dialog"
			:doc="doc"
			:email_template="settings.sales_order_email_template"
			:default_recipient="doc.contact_email"
			:default_cc="doc.contact_email_cc"
		/>

		<Dialog
			v-model="reorder_dialog"
			title="Confirm Reorder"
			message="Are you sure you want to reorder all items from this order?"
			size="lg"
			:actions="[
				{
					label: 'Confirm Reorder',
					variant: 'solid',
					class: 'font-medium',
					theme: 'blue',
					onClick: () => this.reorder_items(),
				},
			]"
		/>
	</div>
</template>

<script>
import AppLogo from "@/components/Utils/AppLogo.vue";
import {Ellipsis, ExternalLink, Printer, RefreshCw, Mail, ListRestart} from "lucide-vue-next";
import OrderStatusBadge from "@/components/Order/OrderStatusBadge.vue";
import {Button, Dropdown} from "frappe-ui";
import {settings} from "@/data/settings";
import EmailDialog from "@/components/Utils/EmailDialog.vue";
import {alert_select_customer, cart} from "@/data/cart";

export default {
	name: "OrderHeader",

	components: {
		AppLogo,
		Ellipsis,
		Button,
		OrderStatusBadge,
		Dropdown,
		Printer,
		Mail,
		EmailDialog,
		ListRestart,
	},

	props: {
		name: {
			type: String,
			required: true,
		},
		doc: {
			type: Object,
			required: true,
		},
		loading: Boolean,
	},

	data() {
		return {
			email_dialog: false,
			reorder_dialog: false,
			settings: settings,
		};
	},

	methods: {
		async reorder_items() {
			await cart.reorder_items(this.name);
			await this.$router.push({name: "CartView"});
			this.reorder_dialog = false;
		},

		show_email_dialog() {
			this.email_dialog = true;
		},
		show_reorder_dialog() {
			if (!cart.customer_or_cart_selected()) {
				alert_select_customer(true);
				return;
			}
			this.reorder_dialog = true;
		},
	},

	computed: {
		menu_options() {
			return [
				{label: "Reorder", icon: ListRestart, onClick: () => this.show_reorder_dialog()},
				{label: "Print", icon: Printer, onClick: () => window.open(this.print_link, "_blank")},
				{label: "Email", icon: Mail, onClick: () => this.show_email_dialog()},
				{label: "Reload", icon: RefreshCw, onClick: () => this.$emit("reload")},
				{
					label: "Open in Desk View",
					icon: ExternalLink,
					condition: () => this.settings.is_system_user,
					onClick: () => window.open(this.desk_link, "_blank"),
				},
			];
		},

		desk_link() {
			return `/app/sales-order/${encodeURIComponent(this.name)}`;
		},

		print_link() {
			return `/api/method/frappe.utils.print_format.download_pdf?doctype=Sales Order&name=${encodeURIComponent(this.name)}`;
		},
	},
};
</script>
