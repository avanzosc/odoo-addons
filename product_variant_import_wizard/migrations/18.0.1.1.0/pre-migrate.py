# Copyright 2026 Ane Gurruchaga - AvanzOSC
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl.html).
from openupgradelib import openupgrade

from odoo.addons.product_code_generator.hooks import migrate_legacy_seasons


@openupgrade.migrate()
def migrate(env, version):
    # product_code_generator (a dependency, so it is migrated first) moves
    # product.season to seasonality, including the templates' seasonality_ids.
    # This call does nothing once that is done: season_id no longer points
    # to product_season, so product_season ids are never mixed up with
    # seasonality ids.
    migrate_legacy_seasons(env.cr)
