# Copyright 2026 Oihane Crucelaegui - AvanzOSC
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl.html).
from openupgradelib import openupgrade

from odoo.addons.product_code_generator.hooks import migrate_legacy_seasons


@openupgrade.migrate()
def migrate(env, version):
    migrate_legacy_seasons(env.cr)
