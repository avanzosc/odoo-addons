# Copyright 2026 Lucía Echeverría - AvanzOSC
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl.html).
from odoo import models
from odoo.exceptions import UserError


class SaleOrder(models.Model):
    _inherit = "sale.order"

    def _create_invoices(self, grouped=False, final=False, date=None):
        unlocked = self.sudo().repair_ids.filtered(
            lambda r: r.state == "done" and not r.is_locked
        )
        if unlocked:
            raise UserError(
                self.env._(
                    "Lock these repair orders before creating the invoice: %s",
                    ", ".join(unlocked.mapped("display_name")),
                )
            )
        return super()._create_invoices(grouped=grouped, final=final, date=date)
