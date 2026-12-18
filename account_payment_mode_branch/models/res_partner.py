# Copyright 2026 Berezi Amubieta - AvanzOSC
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl.html).

from odoo import api, fields, models

PAYMENT_MODE_FIELDS = ("supplier_payment_mode_id", "customer_payment_mode_id")

# Context key set when the payment modes are copied to the other companies.
SYNC_CTX = "account_payment_mode_branch_sync"


class ResPartner(models.Model):
    _inherit = "res.partner"

    # Company dependent as in OCA, also with a version of account_payment_partner
    # where they are not. The payment modes of the parent companies can be chosen.
    supplier_payment_mode_id = fields.Many2one(
        company_dependent=True,
        check_company=True,
        domain="[('payment_type', '=', 'outbound'),"
        "('company_id', 'parent_of', current_company_id)]",
    )
    customer_payment_mode_id = fields.Many2one(
        company_dependent=True,
        check_company=True,
        domain="[('payment_type', '=', 'inbound'),"
        "('company_id', 'parent_of', current_company_id)]",
    )

    @api.model_create_multi
    def create(self, vals_list):
        partners = super().create(vals_list)
        for partner, vals in zip(partners, vals_list, strict=True):
            partner._sync_payment_modes_to_company_family(vals)
        return partners

    def write(self, vals):
        result = super().write(vals)
        self._sync_payment_modes_to_company_family(vals)
        return result

    def _sync_payment_modes_to_company_family(self, vals):
        """Set the same payment modes in the parent company and all its branches,
        as the accounting is shared: the partner has one payment mode for all of
        them, as the journals."""
        mode_vals = {name: vals[name] for name in PAYMENT_MODE_FIELDS if name in vals}
        if not mode_vals or not self or self.env.context.get(SYNC_CTX):
            return
        current = self.env.company
        companies = (
            self.env["res.company"]
            .sudo()
            .search([("id", "child_of", current.root_id.id)])
            - current
        )
        modes = self.env["account.payment.mode"].sudo()
        for company in companies:
            # Only the payment modes that can be used in that company.
            company_vals = {
                name: value
                for name, value in mode_vals.items()
                if not value
                or modes.browse(int(value)).company_id in company.parent_ids
            }
            if company_vals:
                # sudo: the user may not have access to the other companies.
                self.sudo().with_company(company).with_context(
                    **{SYNC_CTX: True}
                ).write(company_vals)
