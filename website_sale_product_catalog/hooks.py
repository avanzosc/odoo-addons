# Copyright 2026 Lucía Echeverría - AvanzOSC
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl.html).

import logging

from openupgradelib import openupgrade

_logger = logging.getLogger(__name__)


def post_init_hook(env):
    if openupgrade.column_exists(env.cr, "product_catalog", "visible_slider"):
        openupgrade.logged_query(
            env.cr,
            """
            UPDATE product_catalog SET is_published = visible_slider;
            """,
        )
