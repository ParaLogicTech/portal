import io

import frappe
from frappe.core.doctype.file.utils import delete_file
from frappe.utils import add_days, nowdate
from PIL import Image

from portal.overrides.item_hooks import unset_is_new_based_on_date
from portal.tests.utils import ITEM, ITEM_HIDDEN_FROM_CUSTOMERS, ITEM_IN_SUBGROUP, PortalTestCase

ITEM_GROUP = "_Test Item Group B - 3"
BRAND = "_Test Portal Brand"


class TestItemImages(PortalTestCase):
	def setUp(self):
		super().setUp()
		self.addCleanup(delete_thumbnails)

	def test_optimized_image_and_thumbnail(self):
		attached_image = attach_image(size=(3000, 1500))
		item = set_image(attached_image.file_url)

		self.assertNotEqual(item.image, attached_image.file_url)
		optimized_file = frappe.get_doc("File", {"file_url": item.image, "is_portal_optimized": 1})
		self.assertEqual((optimized_file.attached_to_name, optimized_file.is_private), (ITEM, 0))
		self.assertEqual(open_image(item.image).size, (1920, 960))

		self.assertEqual(item.thumbnail, optimized_file.thumbnail_url)
		self.assertEqual(open_image(item.thumbnail).size, (600, 300))

		# Saving it again keeps them
		no_of_files = frappe.db.count("File")
		image, thumbnail = item.image, item.thumbnail
		item.save()
		self.assertEqual((item.image, item.thumbnail), (image, thumbnail))
		self.assertEqual(frappe.db.count("File"), no_of_files)

	def test_private_image(self):
		item = set_image(attach_image(is_private=1).file_url)
		self.assertTrue(item.image.startswith("/files/"))

	def test_small_image_is_not_enlarged(self):
		item = set_image(attach_image(size=(100, 50)).file_url)
		self.assertEqual(open_image(item.image).size, (100, 50))
		self.assertEqual(open_image(item.thumbnail).size, (100, 50))

	def test_image_formats(self):
		for image_format, mode, expected_format in (
			("png", "RGBA", "PNG"),
			("jpeg", "CMYK", "JPEG"),
			("webp", "RGBA", "JPEG"),
		):
			attached_image = attach_image(f"_test_portal_format.{image_format}", image_format=image_format, mode=mode)
			image = open_image(set_image(attached_image.file_url).image)
			self.assertEqual(image.format, expected_format)

	def test_rotated_image(self):
		exif = Image.Exif()
		exif[0x0112] = 6  # orientation: turn it a quarter
		item = set_image(attach_image(size=(100, 50), exif=exif).file_url)

		image = open_image(item.image)
		self.assertEqual(image.size, (50, 100))
		self.assertFalse(image.getexif())

	def test_attached_image_is_used(self):
		attach_image()
		item = set_image(None)
		self.assertTrue(item.image)
		self.assertTrue(item.thumbnail)

	def test_removed_image(self):
		# With two attached images, neither is chosen
		attach_image("_test_portal_other_image.jpg", color="blue")
		item = set_image(attach_image().file_url)
		self.assertTrue(item.thumbnail)

		item = set_image(None)
		self.assertFalse(item.image)
		self.assertFalse(item.thumbnail)

	# File URLs that differ only in case are different files, but the database compares them without case
	def test_brand_and_item_names_that_differ_in_case(self):
		item = set_image(attach_image(color="red").file_url)
		brand = frappe.get_doc({"doctype": "Brand", "brand": get_image_name(item).upper()}).insert()
		brand.image = attach_image("_test_portal_brand.jpg", doctype="Brand", name=brand.name, color="blue").file_url
		brand.save()
		self.assertNotEqual(brand.image, item.image)
		self.assertEqual(brand.image.lower(), item.image.lower())

		item.save()
		brand.save()
		self.assertEqual([get_main_color(url) for url in (item.image, item.thumbnail)], ["red", "red"])
		self.assertEqual([get_main_color(url) for url in (brand.image, brand.thumbnail)], ["blue", "blue"])

	def test_new_image_name_that_differs_in_case(self):
		item = set_image(attach_image(color="red").file_url)
		new_image = attach_image(f"{get_image_name(item).swapcase()}.jpg", color="blue")
		self.assertEqual(new_image.file_url.lower(), item.image.lower())

		item = set_image(new_image.file_url)
		self.assertEqual([get_main_color(url) for url in (item.image, item.thumbnail)], ["blue", "blue"])

	def test_item_group_and_brand_images(self):
		brand = frappe.get_doc({"doctype": "Brand", "brand": BRAND}).insert()
		for doc in (frappe.get_doc("Item Group", ITEM_GROUP), brand):
			attached_image = attach_image(doctype=doc.doctype, name=doc.name, size=(3000, 1500))
			doc.image = attached_image.file_url
			doc.save()
			self.assertEqual(open_image(doc.image).size, (1920, 960))
			self.assertEqual(open_image(doc.thumbnail).size, (600, 300))


class TestNewItemRibbon(PortalTestCase):
	def test_expired_date_on_save(self):
		for days, is_new in ((-1, 0), (0, 1), (1, 1), (None, 1)):
			item = frappe.get_doc("Item", ITEM)
			item.sales_portal_is_new = 1
			item.sales_portal_new_until = add_days(nowdate(), days) if days is not None else None
			item.save()
			self.assertEqual(item.sales_portal_is_new, is_new)

	def test_daily_job(self):
		new_until = {
			ITEM: add_days(nowdate(), -1),
			ITEM_IN_SUBGROUP: nowdate(),
			ITEM_HIDDEN_FROM_CUSTOMERS: None,
		}
		for item_code, date in new_until.items():
			frappe.db.set_value("Item", item_code, {"sales_portal_is_new": 1, "sales_portal_new_until": date})

		unset_is_new_based_on_date()
		new_items = frappe.get_all("Item", filters={"name": ["in", list(new_until)], "sales_portal_is_new": 1}, pluck="name")
		self.assertCountEqual(new_items, [ITEM_IN_SUBGROUP, ITEM_HIDDEN_FROM_CUSTOMERS])


def set_image(file_url):
	item = frappe.get_doc("Item", ITEM)
	item.image = file_url
	item.save()
	return item


def attach_image(
	file_name="_test_portal_image.jpg",
	doctype="Item",
	name=ITEM,
	size=(100, 50),
	color="red",
	image_format="jpeg",
	mode="RGB",
	is_private=0,
	**save_args,
):
	content = io.BytesIO()
	Image.new("RGB", size, color).convert(mode).save(content, format=image_format, **save_args)
	return frappe.get_doc({
		"doctype": "File",
		"file_name": file_name,
		"attached_to_doctype": doctype,
		"attached_to_name": name,
		"is_private": is_private,
		"content": content.getvalue(),
	}).insert()


def get_image_name(item):
	# Has a suffix if another test's image has the item's name
	return item.image.removeprefix("/files/").removesuffix(".jpg")


def delete_thumbnails():
	# A rollback deletes the images, but not their thumbnails
	for url in frappe.get_all("File", filters={"file_name": ["like", "_Test%"]}, pluck="thumbnail_url"):
		delete_file(url)


def open_image(file_url):
	folder = "" if file_url.startswith("/private") else "public"
	return Image.open(frappe.get_site_path(folder, file_url.lstrip("/")))


def get_main_color(file_url):
	red, green, blue = open_image(file_url).getpixel((10, 10))
	return "red" if red > blue else "blue"
