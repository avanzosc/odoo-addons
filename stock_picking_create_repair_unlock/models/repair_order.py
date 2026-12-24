# Copyright 2026 Lucía Echeverría - AvanzOSC
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl.html).
from odoo import models
from odoo.exceptions import UserError


class RepairOrder(models.Model):
    _inherit = "repair.order"

    def action_toggle_is_locked(self):
        if self.is_locked:
            self._check_can_unlock()
        result = super().action_toggle_is_locked()
        if self.is_locked:
            # Same as when the repair is ended: it updates the sale order line price
            self.price_in_sale_budget = self.lines_amount_untaxed
        return result

    def _check_can_unlock(self):
        self.ensure_one()
        invoice = self.sudo().invoice_id
        if invoice and invoice.state != "cancel":
            raise UserError(
                self.env._(
                    "The repair order %(repair)s cannot be unlocked because it is in "
                    "the invoice %(invoice)s. If it is a draft, delete it first.",
                    repair=self.display_name,
                    invoice=invoice.display_name,
                )
            )
        picking = self.from_repair_picking_out_id
        if picking.state == "done":
            raise UserError(
                self.env._(
                    "The repair order %(repair)s cannot be unlocked because the "
                    "repaired product has already been delivered in %(picking)s.",
                    repair=self.display_name,
                    picking=picking.display_name,
                )
            )
