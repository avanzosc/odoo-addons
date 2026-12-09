# Copyright 2026 Berezi Amubieta - AvanzOSC
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl.html).

from odoo import _, api, fields, models
from odoo.exceptions import ValidationError


class StockMove(models.Model):
    _inherit = "stock.move"

    gross_weight = fields.Float()
    tare = fields.Float()

    def _get_weighing_gross_weight(self):
        self.ensure_one()
        other_moves = (self.picking_id.move_ids_without_package - self).filtered(
            lambda move: move.tare > 0
        )
        return self.picking_id.initial_gross_weight - sum(
            other_moves.mapped("quantity")
        )

    @api.onchange("tare")
    def _onchange_tare(self):
        for move in self:
            if move.tare > 0:
                move.gross_weight = move._get_weighing_gross_weight()
                if move.tare > move.gross_weight:
                    raise ValidationError(
                        _("The tare weight cannot exceed the gross weight.")
                    )
                move.quantity = move.gross_weight - move.tare
            else:
                move.gross_weight = 0.0
                move.quantity = 0.0
