<template>
	<Combobox
		trigger="button"
		class="w-full"
		:modelValue="modelValue?.value ?? null"
		:options="options"
		:placeholder="placeholder"
		@update:modelValue="handle_change"
	>
		<template v-if="modelValue" #search-suffix>
			<button type="button" title="Clear" class="text-gray-600 hover:text-gray-800" @click="handle_change(null)">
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
		handle_change(value) {
			this.$emit("update:modelValue", (this.options || []).find(d => d.value === value) || null);
		},
	},
};
</script>
