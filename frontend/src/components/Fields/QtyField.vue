<template>
	<div class="qty-field-container field">
		<input
			v-model="display_value.qty"
			class="remove-arrow"
			aria-label="Quantity"
			ref="qty_input"
			@change.stop="this.handle_change"
			@keydown="this.handle_keydown"
			@input="this.handle_qty_input"
			@focus="this.handle_qty_focus"
			@blur="this.set_is_focused"
			type="number"
			inputmode="numeric"
			pattern="[0-9]+([\.,][0-9]+)?"
			min="0"
		/>

		<select
			v-model="display_value.uom"
			class="remove-arrow"
			aria-label="UOM"
			ref="uom_input"
			@change.stop="this.handle_uom_change"
			@focus="this.set_is_focused"
			@blur="this.set_is_focused"
		>
			<option
				v-for="uom in uom_options"
				:key="uom"
				:selected="uom == display_value.uom"
			>
				{{ uom }}
			</option>
		</select>
	</div>
</template>

<script>
import EditableField from "@/mixins/EditableField";

export default {
	name: "QtyField",

	mixins: [EditableField],

	props: {
		qty: {
			type: Number,
			default: 0,
		},
		uom: String,
		uoms: {
			type: Array,
			default: () => [],
		},
	},

	data() {
		return {
			display_value: {
				qty: this.qty,
				uom: this.uom,
			},
		};
	},

	emits: ["change", "update:qty", "update:uom"],

	methods: {
		focus() {
			this.$refs.qty_input?.focus();
		},

		handle_uom_change() {
			this.set_is_edited();
			this.handle_change();
		},

		handle_qty_input() {
			this.set_is_edited();
			if (this.display_value.qty == 0) {
				this.clear_timeout();
				return;
			}
			this.debounced_change(1000);
		},

		handle_qty_focus() {
			this.select_qty_input();
			this.set_is_focused();
		},

		set_is_edited() {
			this.edited = cstr(this.display_value.qty) !== cstr(this.qty) || this.display_value.uom != this.uom;
		},

		select_qty_input() {
			this.$refs.qty_input?.select();
		},

		is_input_focused() {
			return [this.$refs.qty_input, this.$refs.uom_input].includes(document.activeElement);
		},

		is_changed() {
			if (this.display_value.qty == null || this.display_value.qty === "") {
				return false;
			}
			return this.display_value.qty != this.qty || this.display_value.uom != this.uom;
		},

		save_change() {
			this.$emit("update:qty", this.display_value.qty);
			this.$emit("update:uom", this.display_value.uom);
			this.$emit("change", this.display_value.qty, this.display_value.uom);
		},

		show_saved_value() {
			this.display_value.qty = this.qty;
			this.display_value.uom = this.uom;
		},
	},

	computed: {
		uom_options() {
			let uoms = this.uoms || [];
			if (this.display_value.uom && !uoms.find(uom => uom == this.display_value.uom)) {
				uoms = [this.display_value.uom, ...uoms];
			}
			return uoms;
		},
	},

	beforeUnmount() {
		// e.g. the cart sidebar closes right after a change
		if (this.change_timeout) {
			this.trigger_change();
		}
	},
};
</script>

<style lang="scss">
.qty-field-container {
	@apply text-md flex;

	input {
		width: 50px;
		@apply h-full text-sm font-medium text-center border-0 border-r border-gray-400 flex-shrink-0 px-0.5 py-0;
	}
	select {
		width: 100%;
		@apply h-full text-[11.5px] font-medium text-gray-800 border-0 pl-[5px] pr-[16px] py-0;
		background-position: right 0.2rem center;
	}

	&.compact-qty-field select {
		@apply pr-[13px];
		background-position: right 0.1rem center;
	}
}
</style>
