<template>
	<div role="status" aria-label="Loading">
		<div v-for="i in 6" :key="i" class="flex items-center gap-8 h-[41px] px-2 border-b border-gray-200">
			<Skeleton class="h-3.5 w-20 rounded-sm"/>
			<Skeleton class="h-3.5 w-1/3 rounded-sm"/>
			<Skeleton class="h-3.5 w-1/4 rounded-sm"/>
		</div>
	</div>
</template>

<script>
import {Skeleton} from "frappe-ui";

export default {
	name: "PlaceholderRows",

	components: {Skeleton},
};
</script>
