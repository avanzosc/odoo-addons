# Copyright 2026 Lucía Echeverría - AvanzOSC
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl.html).

from odoo import _, api, fields, models
from odoo.exceptions import ValidationError


class ProductCategory(models.Model):
    _inherit = "product.category"

    code = fields.Char(
        size=2,
        required=True,
        default="00",
        help="2-digit code used as the family/subfamily segment of the "
        "automatically generated product reference. Filled from the "
        "category name when it is empty or 00.",
    )

    @api.onchange("name")
    def _onchange_name_code(self):
        """The default code "00" is replaced as an empty one: categories
        are also created by other modules, without a code."""
        if self.name and (not self.code or self.code == "00"):
            self.code = self.name[:2].rjust(2, "0")

    @api.model
    def _prepare_code(self, vals):
        """Pad the code to 2 characters with zeros on the left. Longer codes
        are rejected here: Odoo would cut them to the field size without
        warning."""
        code = vals.get("code") or ""
        if len(code) > 2:
            raise ValidationError(
                _("The category code %(code)s must have 2 characters.", code=code)
            )
        vals["code"] = code.rjust(2, "0")

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            self._prepare_code(vals)
        return super().create(vals_list)

    def write(self, vals):
        if "code" in vals:
            self._prepare_code(vals)
        return super().write(vals)
