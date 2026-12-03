# Copyright 2026 Berezi Amubieta - AvanzOSC
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl.html).

from odoo import models


class AccountPaymentMode(models.Model):
    _inherit = "account.payment.mode"

    # As the journals: a payment mode can be used in its company and its branches.
    _check_company_domain = models.check_company_domain_parent_of
