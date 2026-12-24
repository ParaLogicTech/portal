import frappe

from portal.tests.utils import CUSTOMER, CUSTOMER_USER, SALES_USER, PortalTestCase, get_user_contact


class TestPortalUsers(PortalTestCase):
	def test_duplicate_user(self):
		customer = frappe.get_doc("Customer", CUSTOMER)
		customer.append("portal_users", {"user": CUSTOMER_USER})
		self.assertRaisesRegex(frappe.ValidationError, "Duplicated Portal User", customer.save)

	def test_system_user(self):
		customer = frappe.get_doc("Customer", CUSTOMER)
		customer.append("portal_users", {"user": SALES_USER})
		self.assertRaisesRegex(frappe.ValidationError, "must be of Website User type", customer.save)

	def test_contact_is_linked_with_customer(self):
		contact = frappe.get_doc("Contact", get_user_contact(CUSTOMER_USER))
		self.assertTrue(contact.has_link("Customer", CUSTOMER))

	def test_customer_role_is_removed_from_system_user(self):
		user = frappe.get_doc("User", SALES_USER)
		user.add_roles("Customer")
		self.assertEqual([d.role for d in user.roles], ["Sales User"])
