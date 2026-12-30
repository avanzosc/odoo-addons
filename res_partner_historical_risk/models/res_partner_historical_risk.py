# Copyright 2026 Berezi Amubieta - AvanzOSC
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl.html).

from odoo import fields, models


class ResPartnerHistoricalRisk(models.Model):
    _name = "res.partner.historical.risk"
    _description = "Partner Historical Risk"

    partner_id = fields.Many2one(
        string="Contact",
        comodel_name="res.partner",
        required=True,
        readonly=True,
        index=True,
        ondelete="cascade",
    )
    commercial_partner_id = fields.Many2one(
        string="Commercial Entity",
        comodel_name="res.partner",
        readonly=True,
    )
    sale_type = fields.Many2one(
        string="Sale Order Type",
        comodel_name="sale.order.type",
        readonly=True,
    )
    company_id = fields.Many2one(
        string="Company",
        comodel_name="res.company",
        readonly=True,
    )
    date = fields.Date(readonly=True)
    risk_total_amount = fields.Float(string="Amount Risk", readonly=True)
    credit_policy_amount = fields.Float(readonly=True)
