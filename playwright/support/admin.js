import {randomUUID} from "node:crypto";
import {expect} from "@playwright/test";

/** Makes records through the REST API. They get new names each time, so tests and retries don't share any. */
export class Admin {
	constructor(request) {
		this.request = request;
	}

	async login() {
		await this.post("/api/method/login", {usr: "Administrator", pwd: process.env.ADMIN_PASSWORD || "admin"});
	}

	/** `user` signs in for the customer. A new one is made unless given. */
	async make_customer(values = {}, user = null) {
		user ||= await this.make_user("Customer");
		const customer = await this.insert("Customer", {
			customer_name: `Customer ${randomUUID()}`,
			customer_type: "Individual",
			customer_group: "_Test Customer Group",
			territory: "_Test Territory",
			portal_users: [{user: user.email}],
			...values,
		});

		return {name: customer.name, customer_name: customer.customer_name, user};
	}

	async make_user(role) {
		const user = {email: `${randomUUID()}@example.com`, password: randomUUID()};
		await this.insert("User", {
			email: user.email,
			first_name: "Portal User",
			new_password: user.password,
			send_welcome_email: 0,
			roles: [{role}],
		});

		return user;
	}

	async insert(doctype, values) {
		return (await this.post(`/api/resource/${doctype}`, values)).data;
	}

	async update(doctype, name, values) {
		return (await this.send("put", `/api/resource/${doctype}/${name}`, values)).data;
	}

	async post(url, data) {
		return await this.send("post", url, data);
	}

	async send(method, url, data) {
		const response = await this.request[method](url, {data});
		expect(response.ok(), `${url}: ${response.status()} ${await response.text()}`).toBeTruthy();
		return await response.json();
	}
}
