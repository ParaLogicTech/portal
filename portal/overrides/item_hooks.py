import io
import mimetypes

import frappe
from frappe.core.doctype.file.utils import get_local_image
from frappe.utils import cstr, getdate
from PIL import Image, ImageOps
from pypika import Order
from pypika.functions import Cast


def item_validate(doc, method):
	validate_is_new(doc)
	validate_image(doc)


def item_group_validate(doc, method):
	validate_image(doc)


def brand_validate(doc, method):
	validate_image(doc)


def validate_is_new(doc):
	if doc.sales_portal_is_new and doc.sales_portal_new_until:
		if getdate() > getdate(doc.sales_portal_new_until):
			doc.sales_portal_is_new = 0


def validate_image(doc):
	# Set image field from attached image
	if not doc.image:
		set_attached_file_as_image(doc)

	# Optimize image if not already optimized
	if doc.image:
		new_file_url = get_optimized_image(doc.image, doc.doctype, doc.name, filename=doc.name)
		if new_file_url:
			doc.image = new_file_url

	# Create and set thumbnail if missing
	if doc.image:
		doc.thumbnail = get_thumbnail(doc.image)

	# Remove thumbnail if no image
	if not doc.image and doc.thumbnail:
		doc.thumbnail = None


def set_attached_file_as_image(doc):
	files = frappe.get_all("File", filters={
		"attached_to_doctype": doc.doctype, "attached_to_name": doc.name,
	}, fields=["distinct file_url as file_url"], pluck="file_url")

	images = [f for f in files if frappe.utils.is_image(f)]
	if len(images) == 1:
		doc.image = images[0]


def get_optimized_image(
	file_url,
	attached_to_doctype,
	attached_to_name,
	max_width=1920,
	max_height=1080,
	quality=85,
	filename=None,
):
	if not file_url:
		return None

	# Load File
	file_details = get_file_by_url(
		file_url,
		fields=["name", "file_name", "file_url", "folder", "is_portal_optimized"],
		filters={"attached_to_doctype": attached_to_doctype, "attached_to_name": attached_to_name},
		order_by_desc="is_portal_optimized",
	)
	if not file_details:
		return None
	if file_details.is_portal_optimized:
		return file_details.file_url

	mime_type = mimetypes.guess_type(file_details.file_name)[0]
	if mime_type == "image/svg+xml":
		return file_details.file_url

	image, original_filename, ext = get_local_image(file_url)
	image_format = cstr(image.format).lower()

	# Convert to JPEG if not a standard format
	if image_format not in ["jpeg", "png", "gif"]:
		image_format = "jpeg"
		ext = "jpg"

	# Convert to RGB
	if image_format == "jpeg" and image.mode != "RGB":
		image = image.convert("RGB")

	# Fix orientation
	image = ImageOps.exif_transpose(image)

	# Remove EXIF
	if "exif" in image.info:
		del image.info["exif"]

	# Optimize
	size = (max_width, max_height)
	image.thumbnail(size, Image.Resampling.LANCZOS)

	output = io.BytesIO()
	image.save(
		output,
		format=image_format,
		optimize=True,
		quality=quality,
		save_all=True if image_format == "gif" else None,
	)

	if filename:
		new_filename = f"{filename}.{ext}"
	else:
		new_filename = original_filename.split("/")[-1]
		new_filename = f"{new_filename}_optimized.{ext}"

	new_file_doc = frappe.new_doc("File")
	new_file_doc.content = output.getvalue()
	new_file_doc.file_name = new_filename
	new_file_doc.is_private = 0
	new_file_doc.folder = file_details.folder
	new_file_doc.attached_to_doctype = attached_to_doctype
	new_file_doc.attached_to_name = attached_to_name
	new_file_doc.is_portal_optimized = 1
	# the portal shows it to customers, so keep it public even where Item attachments aren't public
	new_file_doc.save(ignore_permissions=True)

	return new_file_doc.file_url


def get_thumbnail(file_url):
	if not file_url:
		return None

	# Load File
	file_details = get_file_by_url(file_url, fields=["name", "thumbnail_url"], filters={"is_portal_optimized": 1})
	if not file_details:
		return None
	if file_details.thumbnail_url:
		return file_details.thumbnail_url

	doc = frappe.get_doc("File", file_details.name)
	return doc.make_thumbnail(width=600, height=600)


def get_file_by_url(file_url, fields, filters, order_by_desc=None):
	File = frappe.qb.DocType("File")
	query = (
		frappe.qb.from_(File)
		.select(*fields)
		.where(File.file_url == file_url)
		# binary: the database compares text without case, but URLs that differ only in case are different files
		.where(Cast(File.file_url, "BINARY") == file_url)
		.limit(1)
	)
	for fieldname, value in filters.items():
		query = query.where(File[fieldname] == value)
	if order_by_desc:
		query = query.orderby(File[order_by_desc], order=Order.desc)

	files = query.run(as_dict=True)
	return files[0] if files else None


def unset_is_new_based_on_date():
	today_date = getdate()
	frappe.db.sql("""
		update `tabItem`
		set sales_portal_is_new = 0
		where sales_portal_is_new = 1 and sales_portal_new_until < %s
	""", today_date)
