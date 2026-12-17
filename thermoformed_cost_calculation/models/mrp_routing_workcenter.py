# Copyright 2026 AvanzOSC - Lucía Echeverría
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl.html).
from odoo import api, fields, models


class MrpRoutingWorkcenter(models.Model):
    _inherit = "mrp.routing.workcenter"

    frame_id = fields.Many2one(
        string="Frame",
        comodel_name="frame",
    )

    @api.onchange("workcenter_id")
    def _onchange_workcenter_id(self):
        if self.frame_id.workcenter_id != self.workcenter_id:
            self.frame_id = False
