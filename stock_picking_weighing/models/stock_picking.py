# Copyright 2026 Berezi Amubieta - AvanzOSC
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl.html).

from zoneinfo import ZoneInfo

from odoo import api, fields, models


class StockPicking(models.Model):
    _inherit = "stock.picking"

    # Set when the first tare is entered.
    weighing_start_date = fields.Datetime(string="Start Date", copy=False)
    weighing_start_hour = fields.Float(
        string="Start Hour", compute="_compute_weighing_hours"
    )
    # Set when all the operations have a tare.
    weighing_end_date = fields.Datetime(string="End Date", copy=False)
    weighing_end_hour = fields.Float(
        string="End Hour", compute="_compute_weighing_hours"
    )

    # The Validate button is hidden until all the operations are picked.
    weighing_all_picked = fields.Boolean(
        string="All Operations Picked", compute="_compute_weighing_all_picked"
    )

    @api.depends("move_ids_without_package.picked", "move_ids_without_package.state")
    def _compute_weighing_all_picked(self):
        for picking in self:
            picking.weighing_all_picked = all(
                move.picked
                for move in picking.move_ids_without_package
                if move.state != "cancel"
            )

    @api.depends("weighing_start_date", "weighing_end_date")
    @api.depends_context("tz")
    def _compute_weighing_hours(self):
        for picking in self:
            picking.weighing_start_hour = picking._get_local_hour(
                picking.weighing_start_date
            )
            picking.weighing_end_hour = picking._get_local_hour(
                picking.weighing_end_date
            )

    def _get_local_hour(self, date):
        """Return the hour of a datetime in the time zone of the user, as a float."""
        if not date:
            return 0.0
        tz = self.env.context.get("tz") or self.env.user.tz or "UTC"
        local = date.replace(tzinfo=ZoneInfo("UTC")).astimezone(ZoneInfo(tz))
        return local.hour + local.minute / 60 + local.second / 3600

    def _get_weighing_dates_vals(self):
        """Start date: when the first tare is entered. End date: when all the
        operations have a tare; it is emptied if an operation without tare is added."""
        self.ensure_one()
        vals = {}
        moves = self.move_ids_without_package.filtered(
            lambda move: move.state != "cancel"
        )
        moves_with_tare = moves.filtered(lambda move: move.tare > 0)
        now = fields.Datetime.now()
        if moves_with_tare and not self.weighing_start_date:
            vals["weighing_start_date"] = now
        if moves and moves_with_tare == moves:
            if not self.weighing_end_date:
                vals["weighing_end_date"] = now
        elif self.weighing_end_date:
            vals["weighing_end_date"] = False
        return vals

    @api.onchange("move_ids_without_package")
    def _onchange_move_ids_weighing_dates(self):
        self.update(self._get_weighing_dates_vals())

    def _update_weighing_dates(self):
        for picking in self:
            vals = picking._get_weighing_dates_vals()
            if vals:
                picking.write(vals)
