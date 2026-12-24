# Copyright 2026 Lucía Echeverría - AvanzOSC
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl.html).
{
    "name": "Stock Picking Weighing Report",
    "summary": "Weighing ticket report printed from sale pickings",
    "version": "18.0.1.0.0",
    "category": "Inventory/Inventory",
    "license": "AGPL-3",
    "author": "AvanzOSC",
    "website": "https://github.com/avanzosc/odoo-addons",
    "depends": [
        "sale_stock",
        "stock_picking_weighing",
        "l10n_es_deca_oca_origin",
    ],
    "data": [
        "report/stock_picking_weighing_report.xml",
    ],
    "installable": True,
}
