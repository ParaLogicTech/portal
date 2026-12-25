<template>
	<Dropdown :options="menu_options" :side="side" align="end">
		<template #trigger>
			<slot name="trigger">
				<button type="button" class="flex rounded-full transition-shadow hover:ring-2 hover:ring-gray-300" :title="full_name">
					<Avatar :label="full_name" :image="profile_image" shape="circle" :size="size"/>
				</button>
			</slot>
		</template>
		<template #group-label>
			<div class="profile-header flex items-center gap-2 py-1 min-w-[164px]">
				<Avatar :label="full_name" :image="profile_image" shape="circle" size="lg"/>
				<div class="min-w-0">
					<div class="text-sm font-semibold text-gray-900 truncate">{{ full_name }}</div>
					<div v-if="session.user !== full_name" class="text-xs text-gray-600 truncate">{{ session.user }}</div>
				</div>
			</div>
		</template>
	</Dropdown>

	<Dialog
		v-model="logout_dialog"
		title="Log Out"
		message="Are you sure you want to log out?"
		:actions="[
			{
				label: 'Log Out',
				variant: 'solid',
				class: 'font-medium',
				onClick: () => logout(),
			},
		]"
	/>
</template>

<script>
import {Avatar, Dropdown} from "frappe-ui";
import {LayoutDashboard, LogOut} from "lucide-vue-next";
import {settings} from "@/data/settings";
import {session} from "@/data/session";
import {handleRequestError} from "@/utils/alerts";

export default {
	name: "ProfileAvatar",

	components: {Avatar, Dropdown},

	props: {
		side: {type: String, default: "right"},
		size: {type: String, default: "lg"},
	},

	data() {
		return {
			session: session,
			logout_dialog: false,
		};
	},

	computed: {
		settings() {
			return settings.value;
		},

		menu_options() {
			return [{
				group: this.full_name,
				options: [
					{
						label: "Open Desk",
						icon: LayoutDashboard,
						condition: () => this.settings.is_system_user,
						onClick: () => window.open("/app", "_blank"),
					},
					{label: "Log Out", icon: LogOut, onClick: () => this.logout_dialog = true},
				],
			}];
		},

		full_name() {
			return settings.value.user_full_name || session.user;
		},

		profile_image() {
			return settings.value.user_image;
		},
	},

	methods: {
		logout() {
			this.logout_dialog = false;
			session.logout.fetch().catch((e) => {
				handleRequestError(e, "Error Logging Out");
			});
		},
	},
};
</script>

<style>
/* The menu gives its labels a fixed height, for one line */
[data-slot="group-label"]:has(.profile-header) {
	height: auto;
}
</style>
