<template>
	<DatePicker
		:key="picker_key"
		:modelValue="modelValue || ''"
		:format="date_format"
		:weekStart="week_start"
		:typeable="!is_mobile_or_tablet"
		:disabled="disabled"
		placeholder=""
		:openOnFocus="open_on_focus"
		@update:open="handle_open_change"
		@update:modelValue="handle_change"
	>
		<template #suffix="{ open, setOpen }">
			<button
				v-if="modelValue && !disabled"
				type="button"
				title="Clear"
				tabindex="-1"
				class="text-gray-600 hover:text-gray-800"
				@click.stop="clear"
			>
				<X class="h-4 w-4"/>
			</button>
			<Calendar
				v-else-if="!disabled"
				class="h-4 w-4 cursor-pointer text-gray-600 hover:text-gray-800"
				@mousedown.prevent="setOpen(!open)"
			/>
			<!-- An empty slot would show DatePicker's own icon -->
			<span v-else/>
		</template>
	</DatePicker>
</template>

<script>
import {DatePicker} from "frappe-ui";
import {Calendar, X} from "lucide-vue-next";
import {get_user_date_fmt} from "@/utils/formatting";
import {settings} from "@/data/settings";
import {is_mobile_or_tablet} from "@/utils/responsive";

export default {
	name: "DateField",

	components: {Calendar, DatePicker, X},

	props: {
		modelValue: String,
		disabled: Boolean,
	},

	emits: ["update:modelValue", "change"],

	data() {
		return {
			picker_key: 0,
			open_on_focus: true,
			picked: this.modelValue || "",
		};
	},

	methods: {
		// Picking a date moves focus back to the input, which would open the picker again
		handle_open_change(open) {
			if (!open) {
				this.open_on_focus = false;
				setTimeout(() => this.open_on_focus = true);
			}
		},

		clear() {
			this.handle_change("");
			this.picker_key++;
		},

		handle_change(value) {
			this.picked = value;
			this.$emit("update:modelValue", value);
			this.$emit("change", value);
		},
	},

	computed: {
		is_mobile_or_tablet() {
			return is_mobile_or_tablet.value;
		},

		date_format() {
			return get_user_date_fmt().toUpperCase();
		},

		week_start() {
			return (settings.value.first_day_of_the_week || "Monday").toLowerCase();
		},
	},

	watch: {
		// DatePicker ignores picking the date it last had, even if the value has changed since, so it starts over
		modelValue(value) {
			value = value || "";
			if (value !== this.picked) {
				this.picked = value;
				this.picker_key++;
			}
		},
	},
};
</script>
