# Copyright 2026 Berezi Amubieta - AvanzOSC
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl.html).

from odoo import api, models


class AccountMove(models.Model):
    _inherit = "account.move"

    @api.depends("partner_id", "company_id")
    def _compute_payment_mode_id(self):
        """The payment mode is cleared when it does not belong to the company of the
        invoice. Keep it when it belongs to a parent company."""
        previous = {move: move.payment_mode_id for move in self}
        result = super()._compute_payment_mode_id()
        for move in self:
            mode = previous[move]
            if (
                not move.payment_mode_id
                and mode
                and mode.company_id in move.company_id.parent_ids
            ):
                move.payment_mode_id = mode
        return result
