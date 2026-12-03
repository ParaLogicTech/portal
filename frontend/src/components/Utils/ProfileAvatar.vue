<template>
	<Popover :placement="placement">
		<template #target="{ togglePopover }">
			<slot name="target" :toggle="togglePopover">
				<button type="button" class="flex rounded-full transition-shadow hover:ring-2 hover:ring-gray-300" :title="full_name" @click="togglePopover()">
					<Avatar :label="full_name" :image="profile_image" shape="circle" :size="size"/>
				</button>
			</slot>
		</template>
		<template #body="{ close }">
			<div class="bg-white border border-gray-300 rounded shadow-sm p-1 flex flex-col m-1 min-w-[180px]">
				<div class="flex items-center gap-2 px-2 py-1.5 border-b border-gray-200 mb-1">
					<Avatar :label="full_name" :image="profile_image" shape="circle" size="lg"/>
					<div class="min-w-0">
						<div class="text-sm font-semibold text-gray-900 truncate">{{ full_name }}</div>
						<div v-if="session.user !== full_name" class="text-xs text-gray-600 truncate">{{ session.user }}</div>
					</div>
				</div>
				<Button
					v-if="settings.is_system_user"
					variant="ghost"
					theme="gray"
					size="sm"
					label="Open Desk"
					link="/app"
					class="!justify-start"
					@click="close()"
				>
					<template #prefix>
						<LayoutDashboard class="w-4" stroke-width="1.8px"/>
					</template>
				</Button>
				<Button
					variant="ghost"
					theme="gray"
					size="sm"
					label="Log Out"
					class="!justify-start"
					@click="close(); logout_dialog = true;"
				>
					<template #prefix>
						<LogOut class="w-4" stroke-width="1.8px"/>
					</template>
				</Button>
			</div>
		</template>
	</Popover>

	<Dialog
		v-model="logout_dialog"
		:options="{
			title: 'Log Out',
			message: 'Are you sure you want to log out?',
			actions: [
				{
					label: 'Log Out',
					variant: 'solid',
					onClick: () => logout(),
				},
			],
		}"
	/>
</template>

<script>
import {Avatar, Button, Popover} from "frappe-ui";
import {LayoutDashboard, LogOut} from "lucide-vue-next";
import {settings} from "@/data/settings";
import {session} from "@/data/session";
import {handleRequestError} from "@/utils/alerts";

export default {
	name: "ProfileAvatar",

	components: {Avatar, Button, Popover, LayoutDashboard, LogOut},

	props: {
		placement: {type: String, default: "right-end"},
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
}
</script>

