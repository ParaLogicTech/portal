<template>
	<PageProgress/>
	<div class="h-screen overflow-hidden" :style="{'max-height': `${height}px`}">
		<RouterView />
	</div>
	<!-- Closing a toast isn't a click outside an open dialog, which would close the dialog -->
	<div @pointerdown.stop @focusin.stop>
		<ToastProvider/>
	</div>
</template>

<script>
import viewheight from "@/utils/viewheight";
import PageProgress from "@/components/Utils/PageProgress.vue";
import {ToastProvider} from "frappe-ui";
export default {
	name: "App",
	components: {PageProgress, ToastProvider},

	data() {
		return {
			height: viewheight.get_height(100),
		};
	},

	methods: {
		update_height() {
			this.height = viewheight.get_height(100);
		},
	},

	mounted() {
		window.addEventListener("resize", this.update_height);
		window.addEventListener("orientationchange", this.update_height);
	},
};
</script>
