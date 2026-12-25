<template>
	<FormControl
		:modelValue="display_value"
		@update:modelValue="handle_input"
		@change="trigger_change"
		@blur="trigger_change"
	/>
</template>

<script>
import {FormControl} from "frappe-ui";

export default {
	name: "TextField",

	components: {FormControl},

	props: {
		modelValue: String,
	},

	emits: ["update:modelValue", "change"],

	data() {
		return {
			display_value: this.modelValue,
			edited: false,
		};
	},

	methods: {
		handle_input(value) {
			if (value !== this.display_value) {
				this.display_value = value;
				this.edited = true;
			}
		},

		trigger_change() {
			if (!this.edited) {
				return;
			}

			this.edited = false;
			if ((this.display_value || "") !== (this.modelValue || "")) {
				this.$emit("update:modelValue", this.display_value);
				this.$emit("change", this.display_value);
			}
		},

		refresh() {
			// Keep what's being typed
			if (!this.edited) {
				this.display_value = this.modelValue;
			}
		},
	},

	watch: {
		modelValue() {
			this.refresh();
		},
	},
};
</script>
