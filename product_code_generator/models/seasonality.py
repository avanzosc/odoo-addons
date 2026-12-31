# Copyright 2026 Lucía Echeverría - AvanzOSC
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl.html).

from odoo import _, api, fields, models
from odoo.exceptions import ValidationError


class Seasonality(models.Model):
    _inherit = "seasonality"

    code = fields.Char(
        size=3,
        required=True,
        default="000",
        help="3-digit code used as the season segment of the "
        "automatically generated product reference.",
    )

    @api.onchange("name")
    def _onchange_name_code(self):
        """The default code "000" is replaced as an empty one."""
        if self.name and (not self.code or self.code == "000"):
            self.code = self.name[:3].rjust(3, "0")

    @api.model
    def _prepare_code(self, vals):
        """Pad the code to 3 characters with zeros on the left. Longer codes
        are rejected here: Odoo would cut them to the field size without
        warning."""
        code = vals.get("code") or ""
        if len(code) > 3:
            raise ValidationError(
                _("The season code %(code)s must have 3 characters.", code=code)
            )
        vals["code"] = code.rjust(3, "0")

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            self._prepare_code(vals)
        return super().create(vals_list)

    def write(self, vals):
        if "code" in vals:
            self._prepare_code(vals)
        return super().write(vals)
