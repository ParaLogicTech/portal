<template>
	<Dialog
		v-model="model"
		title="Email"
		size="xl"
		:actions="[
			{
				label: 'Send',
				variant: 'solid',
				class: 'font-medium',
				theme: 'blue',
				onClick: () => this.send_email(),
				loadingText: 'Sending',
			},
		]"
	>
		<template #default>
			<div class="form">
				<FormControl
					v-if="settings.is_system_user"
					class="col-row"
					type="email"
					label="To"
					v-model="email_address"
					variant="subtle"
				/>
				<div v-else class="col-row space-y-1.5">
					<label>To</label>
					<div>
						<Autocomplete
							:options="allowed_recipient_options"
							v-model="recipient"
							placeholder="Recipient"
						/>
					</div>
				</div>

				<FormControl
					v-if="settings.is_system_user"
					class="col-row"
					type="email"
					label="Cc"
					v-model="email_address_cc"
					variant="subtle"
				/>
				<div v-else class="col-row space-y-1.5">
					<label>Cc</label>
					<div>
						<Autocomplete
							:options="allowed_recipient_options"
							v-model="cc"
							placeholder="Cc"
						/>
					</div>
				</div>

				<FormControl
					class="col-row"
					type="text"
					label="Subject"
					v-model="email_subject"
					variant="subtle"
					:disabled="message_read_only"
				/>

				<div class="col-row space-y-1.5">
					<label>Message</label>
					<EmailEditor
						v-model="email_message"
						:read_only="message_read_only"
						:tight_lines="tight_lines"
					/>
				</div>
			</div>
		</template>
	</Dialog>
</template>

<script>
import {defineAsyncComponent} from "vue";
import {FormControl} from "frappe-ui";
import Autocomplete from "@/components/Utils/Autocomplete.vue";
import {createAlert, handleRequestError} from "@/utils/alerts";
import {settings} from "@/data/settings";
import {has_tight_lines, to_editor_html, to_email_html} from "@/utils/email_html";
import {session} from "@/data/session";

// Large, so it loads when the dialog first opens
const EmailEditor = defineAsyncComponent(() => import("@/components/Utils/EmailEditor.vue"));

export default {
	name: "EmailDialog",

	components: {Autocomplete, FormControl, EmailEditor},

	props: {
		modelValue: Boolean,
		doc: Object,
		email_template: String,
		default_recipient: String,
		default_cc: String,
	},

	data() {
		return {
			recipient: null,
			cc: null,
			email_subject: "",
			email_message: "",
			template_message: "",
			sending: false,
			settings: settings,
		};
	},

	methods: {
		set_defaults() {
			if (this.model && this.is_loaded) {
				this.set_default_recipient();
				this.set_email_template();
			}
		},

		set_default_recipient() {
			let default_recipient = this.default_recipient;
			if (!default_recipient && !settings.value.is_system_user) {
				default_recipient = session.user;
			}

			if (!this.email_address && default_recipient) {
				this.email_address = default_recipient;
				this.email_address_cc = this.default_cc;
			}
		},

		async set_email_template(force) {
			if (!this.email_template) {
				return;
			}

			if (!force && (this.email_subject || this.email_message)) {
				return;
			}

			try {
				await this.email_template_resource.fetch();
				if (this.email_template_resource.data) {
					this.email_subject = this.email_template_resource.data.subject || "";
					this.template_message = this.email_template_resource.data.message || "";
					this.email_message = to_editor_html(this.template_message);
				}
			} catch (e) {
				// keep the email empty if the template fails to load
			}
		},

		async send_email() {
			try {
				this.sending = true;
				await this.send_email_resource.fetch();
				this.model = false;
			} catch (e) {
				handleRequestError(e, "Error Sending Email");
			} finally {
				this.sending = false;
			}
		},
	},

	computed: {
		// The dialog can be opened before the order and the settings have loaded
		is_loaded() {
			return !!this.doc?.name && settings.value.is_system_user != null;
		},

		model: {
			get() {
				return this.modelValue;
			},
			set(value) {
				this.$emit("update:modelValue", value);
			},
		},

		email_address: {
			get() {
				return this.recipient?.value || "";
			},
			set(value) {
				if (value) {
					this.recipient = {label: value, value: value};
				} else {
					this.recipient = null;
				}
			},
		},

		email_address_cc: {
			get() {
				return this.cc?.value || "";
			},
			set(value) {
				if (value) {
					this.cc = {label: value, value: value};
				} else {
					this.cc = null;
				}
			},
		},

		// The template's own message is sent as it is, unless it's edited
		message_to_send() {
			if (this.email_message === to_editor_html(this.template_message)) {
				return this.template_message;
			}
			return to_email_html(this.email_message, this.tight_lines);
		},

		tight_lines() {
			return has_tight_lines(this.template_message);
		},

		message_read_only() {
			if (settings.value.is_system_user) {
				return false;
			} else {
				return !!this.email_template;
			}
		},

		allowed_recipient_options() {
			return this.allowed_recipients.map(r => {
				return {label: r, value: r};
			});
		},

		allowed_recipients() {
			let allowed = [];
			if (this.default_recipient) {
				allowed.push(this.default_recipient);
			}
			if (this.default_cc) {
				allowed.push(this.default_cc);
			}
			if (session.user && !allowed.includes(session.user)) {
				allowed.push(session.user);
			}
			return allowed;
		},

		email_template_resource() {
			return this.$resources.get_email_template;
		},

		send_email_resource() {
			return this.$resources.send_sales_order_email;
		},
	},

	resources: {
		get_email_template() {
			return {
				url: "portal.sales_portal.api.orders.get_sales_order_email_template",
				method: "POST",
				makeParams() {
					return {
						name: this.doc.name,
					};
				},
			};
		},

		send_sales_order_email() {
			return {
				url: "portal.sales_portal.api.orders.send_sales_order_email",
				method: "POST",
				makeParams() {
					return {
						name: this.doc.name,
						recipient: this.email_address,
						cc: this.email_address_cc,
						subject: this.email_subject,
						message: this.message_to_send,
					};
				},
				onSuccess(data) {
					createAlert({
						"title": "Email Sent",
						"message": `Email successfully sent to ${data}`,
						"variant": "success",
					});
				},
			};
		},
	},

	watch: {
		model() {
			this.set_defaults();
		},

		is_loaded() {
			this.set_defaults();
		},
	},
};
</script>
