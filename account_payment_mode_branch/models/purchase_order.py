# Copyright 2026 Berezi Amubieta - AvanzOSC
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl.html).

from odoo import fields, models


class PurchaseOrder(models.Model):
    _inherit = "purchase.order"

    payment_mode_id = fields.Many2one(
        domain="[('payment_type', '=', 'outbound'),"
        "('company_id', 'parent_of', company_id)]",
    )
