import EditableField from "@/mixins/EditableField";

const NumberField = {
	mixins: [EditableField],

	props: {
		modelValue: {
			type: Number,
			default: 0,
		},
		precision: {
			type: Number,
			default: 2,
		},
	},

	emits: ["update:modelValue"],

	data() {
		return {
			display_value: flt(this.modelValue, this.precision),
		};
	},

	methods: {
		handle_focus() {
			this.set_is_focused();
			this.$nextTick(() => this.select_input());
		},

		focus() {
			this.select_input();
		},

		select_input() {
			this.$el.select();
		},

		is_input_focused() {
			return document.activeElement == this.$el;
		},

		is_changed() {
			if (this.display_value == null || this.display_value === "") {
				return false;
			}
			return flt(this.display_value, this.precision) != flt(this.modelValue, this.precision);
		},

		save_change() {
			this.display_value = flt(this.display_value, this.precision);
			this.$emit("update:modelValue", this.display_value);
		},

		show_saved_value() {
			this.display_value = flt(this.modelValue, this.precision);
		},
	},

	computed: {
		formatted_value: {
			get() {
				if (!this.focused && this.get_formatted_value) {
					return this.get_formatted_value();
				} else {
					return this.display_value;
				}
			},
			set(value) {
				this.display_value = value;
				// As text, so that "100." is still being typed
				this.edited = cstr(value) !== cstr(flt(this.modelValue, this.precision));
			},
		},
	},
};

export default NumberField;
