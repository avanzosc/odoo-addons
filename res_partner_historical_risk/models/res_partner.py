# Copyright 2026 Berezi Amubieta - AvanzOSC
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl.html).

from odoo import api, fields, models


class ResPartner(models.Model):
    _inherit = "res.partner"

    def _historical_risk_vals(self):
        self.ensure_one()
        vals = {
            "partner_id": self.id,
            "commercial_partner_id": self.commercial_partner_id.id,
            "sale_type": self.sale_type.id,
            "company_id": self.env.company.id,
            "date": fields.Date.today(),
            "risk_total_amount": self.risk_total_amount,
            "credit_policy_amount": self.credit_policy_amount,
        }
        return vals

    def _has_historical_risk(self):
        self.ensure_one()
        currency = self.risk_currency_id or self.env.company.currency_id
        return not currency.is_zero(self.risk_sum) or not currency.is_zero(
            self.credit_policy_amount
        )

    def _create_historical_risk(self, only_with_risk=False):
        """Create one snapshot per partner and active company.

        Partners assigned to a company only get the snapshot of that company.

        If there is already a snapshot of the same day, it is updated.

        :param only_with_risk: skip partners with neither risk nor credit policy,
            unless their last snapshot had any: the change to 0 is also stored.
        """
        historical_risk_obj = self.env["res.partner.historical.risk"]
        # Snapshots are read-only for every user, so they are created with sudo:
        # only users allowed to see them can generate them.
        historical_risk_obj.check_access("read")
        historical_risk_obj = historical_risk_obj.sudo()
        vals_list = []
        for company in self.env.companies:
            partners = self.filtered(
                lambda p, company=company: not p.company_id or p.company_id == company
            ).with_company(company)
            if only_with_risk:
                latest = historical_risk_obj.search(
                    [
                        ("partner_id", "in", partners.ids),
                        ("company_id", "=", company.id),
                        ("is_latest", "=", True),
                        "|",
                        ("risk_sum", "!=", 0),
                        ("credit_policy_amount", "!=", 0),
                    ]
                )
                previous_ids = set(latest.partner_id.ids)
                partners = partners.filtered(
                    lambda p, previous_ids=previous_ids: p.id in previous_ids
                    or p._has_historical_risk()
                )
            snapshots = {
                snapshot.partner_id.id: snapshot
                for snapshot in historical_risk_obj.search(
                    [
                        ("partner_id", "in", partners.ids),
                        ("company_id", "=", company.id),
                        ("date", "=", fields.Date.today()),
                    ]
                )
            }
            for partner in partners:
                vals = partner._historical_risk_vals()
                if partner.id in snapshots:
                    snapshots[partner.id].write(vals)
                else:
                    vals_list.append(vals)
        historical_risk_obj.create(vals_list)

    @api.model
    def cron_create_historical_risk(self):
        companies = self.env["res.company"].search([])
        # Risk is only computed for commercial partners
        partners = self.with_context(allowed_company_ids=companies.ids).search(
            ["|", ("is_company", "=", True), ("parent_id", "=", False)]
        )
        partners._create_historical_risk(only_with_risk=True)
