import {computed, ref} from "vue";
import {createRouter, createWebHistory} from "vue-router";
import {createAlert} from "@/utils/alerts";

const base_path = "/sales-portal";

const routes = [
	{
		path: "/",
		name: "MainPage",
		component: () => import("@/pages/MainPage/MainPage.vue"),
		children: [
			{
				name: "MainPageDefault",
				path: "",
				redirect: (to) => {
					return {name: "ItemListView"};
				},
			},
			{
				path: "items",
				name: "ItemListView",
				component: () => import("@/pages/MainPage/ItemListView.vue"),
				meta: {
					show_cart_sidebar: true,
				},
			},
			{
				path: "item-groups",
				name: "ItemGroupListView",
				component: () => import("@/pages/MainPage/ItemGroupListView.vue"),
				meta: {
					show_cart_sidebar: true,
				},
			},
			{
				path: "brands",
				name: "BrandListView",
				component: () => import("@/pages/MainPage/BrandListView.vue"),
				meta: {
					show_cart_sidebar: true,
				},
			},
			{
				path: "cart",
				name: "CartView",
				component: () => import("@/pages/MainPage/CartView.vue"),
			},
			{
				path: "orders",
				children: [
					{
						path: "",
						name: "OrderListView",
						component: () => import("@/pages/MainPage/OrderListView.vue"),
					},
					{
						path: ":name",
						name: "OrderView",
						props: true,
						component: () => import("@/pages/MainPage/OrderView.vue"),
					},
				],
			},
		],
	},
	{
		path: "/login",
		name: "Login",
		beforeEnter(to, from, next) {
			window.location.replace("/login?redirect-to=" + encodeURIComponent(base_path));
		},
	},
];

let router = createRouter({
	history: createWebHistory(base_path),
	routes,
});

const loading_path = ref(null);
export const page_loading = computed(() => loading_path.value !== null);

router.beforeEach((to) => {
	loading_path.value = to.fullPath;
});

router.afterEach((to) => {
	finish_loading(to);
});

router.onError((e, to) => {
	// Ignore if another page was opened meanwhile
	if (!finish_loading(to)) {
		return;
	}

	console.error(e);
	let is_first_page = !router.currentRoute.value.matched.length;
	createAlert({
		title: "Error Loading Page",
		message: "Please check your connection and reload",
		variant: "error",
		timeout: is_first_page ? Infinity : 10,
		// Browsers don't download code that failed to load again until a reload
		action: {label: "Reload", onClick: () => window.location.assign(router.resolve(to).href)},
	});
});

function finish_loading(to) {
	if (loading_path.value !== to.fullPath) {
		return false;
	}

	loading_path.value = null;
	return true;
}

/** Loads the code of the other pages in the background, so that they open at once */
export async function preload_pages() {
	if (!navigator.onLine) {
		return;
	}

	const components = router.getRoutes().flatMap(route => Object.values(route.components || {}));
	try {
		for (const component of components) {
			if (typeof component == "function") {
				await component();
			}
		}
	} catch {
		// Opening the page shows the error
	}
}

export default router;
