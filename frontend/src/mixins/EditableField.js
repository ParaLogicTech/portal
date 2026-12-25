const waiting_fields = new Set();

/** Saves the changes that fields are still waiting to save, e.g. before an order is placed */
export function save_waiting_changes() {
	[...waiting_fields].forEach(field => field.trigger_change());
}

/**
 * A field that keeps what's typed until it's saved, and otherwise shows the saved value.
 * Components define is_input_focused(), is_changed(), save_change() and show_saved_value(),
 * and set `edited` while typing.
 */
const EditableField = {
	emits: ["arrow-up", "arrow-down", "focus", "blur"],

	data() {
		return {
			change_timeout: null,
			focused: false,
			edited: false,
		};
	},

	methods: {
		handle_keydown(e) {
			if (e.code == "ArrowUp") {
				e.preventDefault();
				this.$emit("arrow-up", e);
			} else if (e.code == "ArrowDown") {
				e.preventDefault();
				this.$emit("arrow-down", e);
			}
		},

		handle_change() {
			this.debounced_change(150);
		},

		set_is_focused() {
			let previous_focused = this.focused;
			this.focused = this.is_input_focused();

			if (previous_focused == this.focused) {
				return;
			}

			if (this.focused) {
				this.$emit("focus");
				return;
			}

			this.$emit("blur");
			if (this.is_changed()) {
				this.debounced_change(150);
			} else {
				this.edited = false;
			}
		},

		debounced_change(wait) {
			this.clear_timeout();
			this.change_timeout = setTimeout(this.trigger_change, wait);
			waiting_fields.add(this);
		},

		trigger_change() {
			this.clear_timeout();
			this.edited = false;

			if (this.is_changed()) {
				this.save_change();
			}
		},

		clear_timeout() {
			if (this.change_timeout) {
				clearTimeout(this.change_timeout);
				this.change_timeout = null;
				waiting_fields.delete(this);
			}
		},

		refresh() {
			// Keep what's being typed
			if (!this.edited) {
				this.show_saved_value();
			}
		},
	},
};

export default EditableField;
