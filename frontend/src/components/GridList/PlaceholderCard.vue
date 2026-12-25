<template>
	<div v-if="view_type == 'List View'" class="card item-card flex h-[120px]">
		<Skeleton class="w-[120px] flex-none rounded-l"/>
		<div class="p-3 w-full">
			<Skeleton class="h-3.5 w-1/2 rounded-sm"/>
		</div>
	</div>
	<div v-else class="card item-card">
		<Skeleton class="h-[220px] rounded-t"/>
		<div class="p-3">
			<Skeleton class="h-3.5 w-2/3 rounded-sm"/>
		</div>
	</div>
</template>

<script>
import {Skeleton} from "frappe-ui";

export default {
	name: "PlaceholderCard",

	components: {Skeleton},

	props: {
		view_type: String,
	},
};
</script>
