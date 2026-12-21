# Copyright 2026 Berezi Amubieta - AvanzOSC
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl.html).

from odoo import _, api, fields, models
from odoo.exceptions import ValidationError


class StockMove(models.Model):
    _inherit = "stock.move"

    # The DeCA weight is the gross weight: what the truck weighs.
    tare = fields.Float()
    weighing_discount = fields.Float(
        string="Discount",
        help="Weight discounted from the quantity. It must be lower than the tare.",
    )

    @api.constrains("tare", "weighing_discount")
    def _check_weighing_discount(self):
        for move in self:
            move._check_weighing_discount_value()

    def _check_weighing_discount_value(self):
        self.ensure_one()
        if self.weighing_discount < 0:
            raise ValidationError(_("The discount cannot be negative."))
        if self.weighing_discount and self.weighing_discount >= self.tare:
            raise ValidationError(
                _(
                    "The discount of %(product)s must be lower than the tare: enter "
                    "the tare first.",
                    product=self.product_id.display_name,
                )
            )

    @api.model_create_multi
    def create(self, vals_list):
        moves = super().create(vals_list)
        # Also when the tare is not entered from the picking form.
        moves.filtered("tare").picking_id._update_weighing_dates()
        return moves

    def write(self, vals):
        pickings = self.picking_id
        result = super().write(vals)
        if {"tare", "picking_id", "state"} & vals.keys():
            (pickings | self.picking_id)._update_weighing_dates()
        return result

    def _check_weighing_tare(self):
        """The tare can be entered before the DeCA weight: it is only compared
        with the DeCA weight when there is one."""
        self.ensure_one()
        if self.deca_weight and self.tare > self.deca_weight:
            raise ValidationError(_("The tare weight cannot exceed the DeCA weight."))

    def _set_weighing_quantity(self):
        """Net weight: DeCA weight (gross weight) - tare - discount, if there is a
        DeCA weight."""
        self.ensure_one()
        if self.deca_weight:
            quantity = self.deca_weight - self.tare - self.weighing_discount
            if self.quantity != quantity:
                self.quantity = quantity

    @api.onchange("deca_weight", "tare", "weighing_discount")
    def _onchange_weighing(self):
        """Only the edited operation is weighed: the others are not changed."""
        for move in self:
            move._check_weighing_tare()
            move._check_weighing_discount_value()
            move._set_weighing_quantity()

    @api.onchange("weighing_discount")
    def _onchange_weighing_discount_picked(self):
        for move in self:
            if move.weighing_discount > 0:
                move.picked = True
