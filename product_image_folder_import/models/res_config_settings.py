# Copyright 2026 AvanzOSC
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl.html).
from odoo import _, fields, models
from odoo.exceptions import UserError

from .product_product import FOLDER_PATH_PARAM


class ResConfigSettings(models.TransientModel):
    _inherit = "res.config.settings"

    product_image_folder_path = fields.Char(
        string="Product Images Folder",
        config_parameter=FOLDER_PATH_PARAM,
        help="Server folder with the product images. File names must end with "
        "'<barcode> - NN.ext'. The image 01 is used as product image and the "
        "rest as extra product media. Non image files are ignored.",
    )

    def action_import_product_images_from_folder(self):
        self.ensure_one()
        if not self.product_image_folder_path:
            raise UserError(_("Set the product images folder first."))
        self.env["ir.config_parameter"].sudo().set_param(
            FOLDER_PATH_PARAM, self.product_image_folder_path
        )
        result = self.env["product.product"]._import_images_from_folder(
            self.product_image_folder_path
        )
        message = _(
            "%(images)s images imported in %(products)s products. "
            "%(skipped)s images already loaded.",
            images=result["images"],
            products=result["products"],
            skipped=result["skipped"],
        )
        if result["not_found"]:
            message += "\n" + _(
                "Barcodes not found: %s", ", ".join(result["not_found"])
            )
        if result["errors"]:
            message += "\n" + _("Errors: %s", "; ".join(result["errors"]))
        problems = result["not_found"] or result["errors"]
        return {
            "type": "ir.actions.client",
            "tag": "display_notification",
            "params": {
                "title": _("Product image import"),
                "message": message,
                "type": "warning" if problems else "success",
                "sticky": bool(problems),
            },
        }
