<template>
	<Transition name="loading-fade" type="transition">
		<div v-if="page_loading" class="page-progress" role="progressbar" aria-label="Loading page"></div>
	</Transition>
</template>

<script>
import {page_loading} from "@/router";

export default {
	name: "PageProgress",

	computed: {
		page_loading() {
			return page_loading.value;
		},
	},
};
</script>

<style scoped lang="scss">
.page-progress {
	@apply fixed top-0 inset-x-0 h-[3px] z-50 bg-blue-500 pointer-events-none origin-left;
	// Waits 150ms, so that quick page changes don't flash
	animation: page-progress 10s cubic-bezier(0, 0.7, 0.2, 1) 150ms both;
}

@keyframes page-progress {
	from {
		transform: scaleX(0);
	}

	to {
		transform: scaleX(0.95);
	}
}
</style>
