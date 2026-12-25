<template>
	<Combobox
		class="w-full"
		:openOnFocus="true"
		:modelValue="modelValue?.value ?? null"
		:options="options"
		:placeholder="placeholder"
		@update:modelValue="handle_change"
		@click="select_shown_value"
	>
		<template v-if="modelValue" #suffix="{ clear, close }">
			<button
				type="button"
				title="Clear"
				tabindex="-1"
				class="text-gray-600 hover:text-gray-800"
				@pointerdown.stop
				@mousedown.prevent
				@click.stop="clear(); close();"
			>
				<X class="h-4 w-4"/>
			</button>
		</template>
	</Combobox>
</template>

<script>
import {Combobox} from "frappe-ui";
import {X} from "lucide-vue-next";

export default {
	name: "Autocomplete",

	components: {Combobox, X},

	props: {
		/** The selected option, not only its value */
		modelValue: Object,
		options: Array,
		placeholder: String,
	},

	emits: ["update:modelValue"],

	methods: {
		// So that typing replaces the selected option instead of adding to it
		select_shown_value(e) {
			if (this.modelValue && e.target.value === this.modelValue.label) {
				e.target.select();
			}
		},

		handle_change(value) {
			this.$emit("update:modelValue", (this.options || []).find(d => d.value === value) || null);
		},
	},
};
</script>
