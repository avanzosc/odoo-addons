# Copyright 2026 Lucía Echeverría - AvanzOSC
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl.html).
from odoo import models
from odoo.exceptions import UserError


class RepairOrder(models.Model):
    _inherit = "repair.order"

    def _check_repair_reopen(self):
        result = super()._check_repair_reopen()
        invoice = self.sudo().invoice_id
        if invoice and invoice.state != "cancel":
            raise UserError(
                self.env._(
                    "The repair order %(repair)s cannot be reopened because it is in "
                    "the invoice %(invoice)s. If it is a draft, delete it first.",
                    repair=self.display_name,
                    invoice=invoice.display_name,
                )
            )
        picking = self.from_repair_picking_out_id
        if picking.state == "done":
            raise UserError(
                self.env._(
                    "The repair order %(repair)s cannot be reopened because the "
                    "repaired product has already been delivered in %(picking)s.",
                    repair=self.display_name,
                    picking=picking.display_name,
                )
            )
        return result

    def create_out_picking_repair(self):
        # The repaired product is already in the out picking since the first time the
        # repair was ended: adding it again would duplicate its quantity.
        picking = self.from_repair_picking_out_id
        if self.is_reopened and picking and picking.state != "cancel":
            return
        return super().create_out_picking_repair()
