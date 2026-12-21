# Copyright 2026 Alfredo de la Fuente - AvanzOSC
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl.html).
{
    "name": "Stock Account Cost",
    "version": "18.0.1.0.0",
    "category": "Inventory/Inventory",
    "website": "https://github.com/avanzosc/odoo-addons",
    "author": "AvanzOSC",
    "license": "AGPL-3",
    "depends": ["stock_account", "product_cost_security_read_permission"],
    "data": [
        "views/stock_valuation_layer_views.xml",
    ],
    "installable": True,
    "auto_install": True,
}
