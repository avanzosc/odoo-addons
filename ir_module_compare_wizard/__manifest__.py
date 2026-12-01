# Copyright 2024 Unai Beristain, Ana Juaristi - AvanzOSC
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl.html).

{
    "name": "Module Comparing Wizard",
    "version": "20.0.1.0.0",
    "category": "Hidden/Tools",
    "license": "AGPL-3",
    "author": "AvanzOSC",
    "website": "https://github.com/avanzosc/odoo-addons",
    "depends": [
        "base_import_wizard",
    ],
    "data": [
        "security/ir.access.csv",
        "views/ir_module_import_views.xml",
        "views/ir_module_import_line_views.xml",
        "views/migration_category_views.xml",
        "views/ir_module_compare_wizard_menus.xml",
    ],
    "installable": True,
}
