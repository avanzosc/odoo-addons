# Copyright 2026 AvanzOSC
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl.html).
import base64
import logging
import re
from collections import defaultdict
from pathlib import Path

from odoo import _, api, fields, models
from odoo.exceptions import UserError
from odoo.tools.mimetypes import guess_mimetype

_logger = logging.getLogger(__name__)

FOLDER_PATH_PARAM = "product_image_folder_import.folder_path"
IMAGE_EXTENSIONS = {".png", ".jpg", ".jpeg", ".gif", ".webp"}
IMAGE_MIMETYPES = {"image/png", "image/jpeg", "image/gif", "image/webp"}
# Example: "YOW - Surfskate Complete - Arica - 10.5 x 33 - 8433975465970 - 01.png"
# The barcode is the numeric block before the " - NN" suffix.
FILENAME_PATTERN = re.compile(
    r"^(?:.*\s-\s)?(?P<barcode>\d+)\s-\s(?P<number>\d+)\.[^.]+$"
)
MAIN_IMAGE_NUMBER = 1


class ProductProduct(models.Model):
    _inherit = "product.product"

    folder_main_image_name = fields.Char(
        string="Imported Main Image Name",
        copy=False,
        help="Name of the image file imported from the folder as main image.",
    )

    @api.model
    def _cron_import_images_from_folder(self):
        folder_path = (
            self.env["ir.config_parameter"].sudo().get_param(FOLDER_PATH_PARAM)
        )
        if not folder_path:
            _logger.warning("Product image import: no folder path configured.")
            return
        self._import_images_from_folder(folder_path)

    @api.model
    def _get_folder_image_files(self, folder_path):
        """Return {barcode: [(number, path), ...]} with only image files of
        the folder whose name follows the expected pattern. Any other file is
        ignored."""
        folder = Path(folder_path)
        if not folder.is_dir():
            raise UserError(_("The folder '%s' does not exist.", folder_path))
        images_by_barcode = defaultdict(list)
        for file_path in sorted(folder.iterdir()):
            if (
                not file_path.is_file()
                or file_path.suffix.lower() not in IMAGE_EXTENSIONS
            ):
                continue
            match = FILENAME_PATTERN.match(file_path.name)
            if not match:
                _logger.info(
                    "Product image import: skipping '%s', name does not match "
                    "the expected pattern.",
                    file_path.name,
                )
                continue
            images_by_barcode[match.group("barcode")].append(
                (int(match.group("number")), file_path)
            )
        return images_by_barcode

    @api.model
    def _import_images_from_folder(self, folder_path):
        result = {
            "products": 0,
            "images": 0,
            "skipped": 0,
            "not_found": [],
            "errors": [],
        }
        images_by_barcode = self._get_folder_image_files(folder_path)
        for barcode, images in images_by_barcode.items():
            product = self.with_context(active_test=False).search(
                [("barcode", "=", barcode)], limit=1
            )
            if not product:
                result["not_found"].append(barcode)
                _logger.warning(
                    "Product image import: no product with barcode '%s'.", barcode
                )
                continue
            imported = product._import_folder_images(sorted(images), result)
            if imported:
                result["products"] += 1
                result["images"] += imported
        _logger.info(
            "Product image import from '%s': %s images in %s products, "
            "%s already loaded, %s barcodes not found, %s errors.",
            folder_path,
            result["images"],
            result["products"],
            result["skipped"],
            len(result["not_found"]),
            len(result["errors"]),
        )
        return result

    def _import_folder_images(self, images, result):
        """Import the images of this variant. The image number 01 is used as
        the product image, the rest as extra product media ordered by number.
        If the product already has a main image, the image 01 is added as
        extra product media instead. While the main image imported from the
        folder is still set, any image 01 is skipped even if its name changed;
        if that main image is removed, the image 01 is loaded again.
        Images whose name matches an already loaded extra image are skipped.
        Return the number of imported images."""
        self.ensure_one()
        imported = 0
        existing_names = set(self.product_variant_image_ids.mapped("name"))
        for number, file_path in images:
            name = file_path.stem
            is_main = number == MAIN_IMAGE_NUMBER
            main_loaded = bool(self.folder_main_image_name and self.image_1920)
            if name in existing_names or (is_main and main_loaded):
                result["skipped"] += 1
                continue
            try:
                content = file_path.read_bytes()
                if guess_mimetype(content) not in IMAGE_MIMETYPES:
                    raise UserError(_("The file is not a valid image."))
                image = base64.b64encode(content)
                with self.env.cr.savepoint():
                    if is_main and not self.image_1920:
                        self.write(
                            {"image_1920": image, "folder_main_image_name": name}
                        )
                    else:
                        self.env["product.image"].create(
                            {
                                "name": name,
                                "sequence": number,
                                "product_tmpl_id": self.product_tmpl_id.id,
                                "product_variant_id": self.id,
                                "image_1920": image,
                            }
                        )
                        existing_names.add(name)
            except Exception as error:
                result["errors"].append(f"{file_path.name}: {error}")
                _logger.warning(
                    "Product image import: error importing '%s': %s",
                    file_path.name,
                    error,
                )
            else:
                imported += 1
        return imported
