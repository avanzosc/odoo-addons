# Copyright 2026 Berezi Amubieta - AvanzOSC
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl.html).

from odoo import api, fields, models
from odoo.osv import expression
from odoo.tools import SQL, float_round


class ResPartnerHistoricalRisk(models.Model):
    _name = "res.partner.historical.risk"
    _description = "Partner Historical Risk"
    _sql_constraints = [
        (
            "partner_company_date_uniq",
            "unique(partner_id, company_id, date)",
            "There is already a risk snapshot for this contact, company and date.",
        )
    ]

    partner_id = fields.Many2one(
        string="Contact",
        comodel_name="res.partner",
        required=True,
        readonly=True,
        index=True,
        ondelete="cascade",
    )
    commercial_partner_id = fields.Many2one(
        string="Commercial Entity", comodel_name="res.partner", readonly=True
    )
    sale_type = fields.Many2one(
        string="Sale Order Type", comodel_name="sale.order.type", readonly=True
    )
    company_id = fields.Many2one(
        string="Company", comodel_name="res.company", readonly=True
    )
    date = fields.Date(readonly=True)
    risk_total_amount = fields.Float(string="Amount Risk", readonly=True)
    credit_policy_amount = fields.Float(readonly=True)
    risk_sum = fields.Float(
        string="Sum of Risk",
        compute="_compute_risk_sum",
        store=True,
        help="Risk without subtracting the credit policy amount",
    )
    is_latest = fields.Boolean(
        string="Latest Snapshot",
        compute="_compute_is_latest",
        search="_search_is_latest",
        help="Last snapshot of the contact in the company",
    )

    @api.depends("risk_total_amount", "credit_policy_amount")
    def _compute_risk_sum(self):
        for record in self:
            # Rounded to remove the float noise, so that no risk is exactly 0
            record.risk_sum = float_round(
                record.risk_total_amount + record.credit_policy_amount,
                precision_digits=6,
            )

    @api.depends("partner_id", "company_id", "date")
    def _compute_is_latest(self):
        latest = self.search([("id", "in", self.ids), ("is_latest", "=", True)])
        for record in self:
            record.is_latest = record in latest

    @api.model
    def _search_is_latest(self, operator, value):
        if operator not in ("=", "!="):
            raise NotImplementedError()
        self.flush_model(["partner_id", "company_id", "date"])
        # Old snapshots without company are replaced by those of any company
        query = SQL(
            """(
                SELECT risk.id
                  FROM res_partner_historical_risk risk
                 WHERE NOT EXISTS (
                    SELECT 1
                      FROM res_partner_historical_risk newer
                     WHERE newer.partner_id = risk.partner_id
                       AND (
                            newer.company_id = risk.company_id
                            OR risk.company_id IS NULL
                       )
                       AND (newer.date, newer.id) > (risk.date, risk.id)
                 )
            )"""
        )
        domain = [("id", "in", query)]
        if (operator == "=") != bool(value):
            domain = ["!"] + expression.normalize_domain(domain)
        return domain
