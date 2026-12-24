<template>
	<img class="app-logo" :src="logo_url" alt="Sales Portal">
</template>

<script>
export default {
	name: "AppLogo",

	data() {
		return {
			// Served by Frappe from portal/public/images, outside the frontend build
			logo_url: "/assets/portal/images/sales-portal-logo-rounded.svg",
		};
	},
};
</script>

<style scoped>
	.app-logo {
		flex: none;
		width: 28px;
		height: 28px;
		margin-right: 8px;
	}
</style>
