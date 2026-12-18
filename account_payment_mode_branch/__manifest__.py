# Copyright 2026 Berezi Amubieta - AvanzOSC
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl.html).
{
    "name": "Account Payment Mode Branch",
    "version": "18.0.1.0.0",
    "summary": "Branches can use the payment modes of their parent company.",
    "category": "Accounting/Accounting",
    "license": "AGPL-3",
    "author": "AvanzOSC",
    "website": "https://github.com/avanzosc/odoo-addons",
    "depends": [
        "account_payment_partner",
        "account_payment_purchase",
        "account_payment_sale",
    ],
    "data": ["views/account_move_views.xml"],
    "pre_init_hook": "pre_init_hook",
    "post_init_hook": "post_init_hook",
    "uninstall_hook": "uninstall_hook",
    "installable": True,
}
