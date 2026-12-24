import frappe


def after_install():
	setup_customer_role_profile()


def setup_customer_role_profile():
	setup_customer_role()

	changed = False

	if frappe.db.exists("Role Profile", "Customer"):
		doc = frappe.get_doc("Role Profile", "Customer")
	else:
		doc = frappe.new_doc("Role Profile")
		doc.role_profile = "Customer"
		changed = True

	if "Customer" not in [d.role for d in doc.get("roles")]:
		doc.append("roles", {"role": "Customer"})
		changed = True

	if changed:
		doc.save()


def setup_customer_role():
	if not frappe.db.exists("Role", "Customer"):
		frappe.get_doc({"doctype": "Role", "role_name": "Customer", "desk_access": 0}).insert(ignore_permissions=True)
		return

	# frappe creates roles with desk access, which makes portal users System Users
	role = frappe.get_doc("Role", "Customer")
	if role.desk_access:
		role.desk_access = 0
		role.save()
