# Copyright 2026 Oihane Crucelaegui - AvanzOSC
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl.html).
import logging

from openupgradelib import openupgrade

_logger = logging.getLogger(__name__)


@openupgrade.migrate()
def migrate(env, version):
    cr = env.cr
    if not openupgrade.table_exists(cr, "product_season"):
        return
    if not openupgrade.column_exists(cr, "seasonality", "code"):
        openupgrade.logged_query(
            cr, "ALTER TABLE seasonality ADD COLUMN code character varying"
        )
    openupgrade.logged_query(
        cr,
        """
        INSERT INTO seasonality
            (id, name, code, create_uid, create_date, write_uid, write_date)
        SELECT id, name, LPAD(LEFT(name, 3), 3, '0'),
            create_uid, create_date, write_uid, write_date
        FROM product_season
        ON CONFLICT (id) DO NOTHING
        """,
    )
    openupgrade.logged_query(
        cr,
        """
        SELECT setval(
            pg_get_serial_sequence('seasonality', 'id'),
            COALESCE((SELECT MAX(id) FROM seasonality), 1)
        )
        """,
    )
    # season_id now points to seasonality: drop the foreign keys to
    # product_season so that the ORM creates the new ones.
    for table, constraint in (
        ("product_template", "product_template_season_id_fkey"),
        ("product_code", "product_code_season_id_fkey"),
    ):
        if openupgrade.table_exists(cr, table):
            openupgrade.logged_query(
                cr,
                f'ALTER TABLE "{table}" DROP CONSTRAINT IF EXISTS "{constraint}"',
            )
