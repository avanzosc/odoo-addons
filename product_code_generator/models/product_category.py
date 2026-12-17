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
    def _check_code_size(self, code):
        if code and len(code) > 2:
            raise ValidationError(
                _("Code must be 2-character long. Please enter a correct one.")
            )

    @api.constrains("code", "parent_id")
    def _check_code_unique(self):
        """Families (and the subfamilies of a family) build different
        prefixes: the code is unique among the categories with the same
        parent. "00" is left out: it is the default code, the same one used
        for products without a family or subfamily."""
        for category in self.filtered(lambda c: c.code and c.code != "00"):
            other = self.search(
                [
                    ("id", "!=", category.id),
                    ("parent_id", "=", category.parent_id.id),
                    ("code", "=", category.code),
                ],
                limit=1,
            )
            if other:
                raise ValidationError(
                    _(
                        "The code %(code)s is already used by the category "
                        "%(other)s, which has the same parent category.",
                        code=category.code,
                        other=other.display_name,
                    )
                )

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get("code"):
                self._check_code_size(vals["code"])
                vals["code"] = vals["code"].rjust(2, "0")
        return super().create(vals_list)

    def write(self, vals):
        if vals.get("code"):
            self._check_code_size(vals["code"])
            vals["code"] = vals["code"].rjust(2, "0")
        return super().write(vals)
