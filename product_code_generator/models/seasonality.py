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

    @api.constrains("code")
    def _check_code_unique(self):
        """The code has 3 characters and each season has its own, so that each
        one builds a different prefix. Only "000" can be repeated: it is the
        one used for products without a season. Longer codes are rejected in
        _prepare_code, before Odoo cuts them to the field size."""
        for season in self.filtered("code"):
            if len(season.code) != 3:
                raise ValidationError(
                    _(
                        "The season code %(code)s must have 3 characters.",
                        code=season.code,
                    )
                )
            if season.code == "000":
                continue
            other = self.with_context(active_test=False).search(
                [("id", "!=", season.id), ("code", "=", season.code)], limit=1
            )
            if other:
                raise ValidationError(
                    _(
                        "The code %(code)s is already used by the season %(other)s.",
                        code=season.code,
                        other=other.display_name,
                    )
                )

    @api.model
    def _prepare_code(self, vals):
        """Pad the code to 3 characters with zeros on the left. Longer codes
        are rejected here: Odoo would cut them to the field size without
        warning before _check_code sees them."""
        code = vals.get("code") or ""
        if len(code) > 3:
            raise ValidationError(
                _("The brand code %(code)s must have 2 characters.", code=code)
            )
        vals["code"] = code.rjust(3, "0")

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            self._prepare_code(vals)
        return super().create(vals_list)

    def write(self, vals):
        if vals.get("code"):
            self._prepare_code(vals)
        return super().write(vals)
