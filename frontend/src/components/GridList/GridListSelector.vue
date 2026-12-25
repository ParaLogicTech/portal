<template>
	<TabButtons
		size="md"
		class="flex items-center [&>*]:p-0.5 [&>*]:rounded-[11px]"
		:options="options"
		:modelValue="modelValue"
		@update:modelValue="$emit('update:modelValue', $event)"
	/>
</template>

<script>
import {TabButtons} from "frappe-ui";
import {LayoutGrid, LayoutList} from "lucide-vue-next";

export default {
	name: "GridListSelector",

	components: {TabButtons},

	props: {
		modelValue: {
			type: String,
			required: true,
		},
	},

	emits: ["update:modelValue"],

	data() {
		return {
			options: [
				{label: "Grid View", value: "Grid View", icon: LayoutGrid},
				{label: "List View", value: "List View", icon: LayoutList},
			],
		};
	},
};
</script>
