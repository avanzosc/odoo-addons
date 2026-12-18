# Copyright 2026 Lucía Echeverría - AvanzOSC
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl.html).

import logging

from openupgradelib import openupgrade

_logger = logging.getLogger(__name__)

# Tables whose season_id column pointed to the legacy product.season
SEASON_TABLES = ("product_template", "product_code")


def pre_init_hook(env):
    migrate_legacy_seasons(env.cr)


def migrate_legacy_seasons(cr):
    """Replace the legacy product.season (whose 3-character name was the
    season code) with OCA's seasonality: every product.season gets a
    seasonality with the same name and code (an existing one with that
    name is reused), and the season_id columns are moved to it.
    Used on install (pre_init_hook) and on upgrade (18.0.1.0.0)."""
    if not openupgrade.table_exists(
        cr, "product_season"
    ) or not openupgrade.table_exists(cr, "seasonality"):
        return
    tables = [table for table in SEASON_TABLES if _points_to_product_season(cr, table)]
    if not tables:
        _logger.info("No season_id column points to product_season: nothing to do")
        return

    if not openupgrade.column_exists(cr, "seasonality", "code"):
        openupgrade.logged_query(
            cr, "ALTER TABLE seasonality ADD COLUMN code character varying"
        )
    openupgrade.logged_query(
        cr,
        """
        INSERT INTO seasonality
            (name, code, create_uid, create_date, write_uid, write_date)
        SELECT legacy.name, LPAD(LEFT(legacy.name, 3), 3, '0'),
            legacy.create_uid, legacy.create_date,
            legacy.write_uid, legacy.write_date
        FROM product_season legacy
        WHERE NOT EXISTS (
            SELECT 1 FROM seasonality season WHERE season.name = legacy.name
        )
        """,
    )
    # Reused seasonalities may have no code yet
    openupgrade.logged_query(
        cr,
        """
        UPDATE seasonality
        SET code = LPAD(LEFT(name, 3), 3, '0')
        WHERE code IS NULL OR code = ''
        """,
    )
    openupgrade.logged_query(
        cr,
        """
        CREATE TEMPORARY TABLE product_season_map AS
        SELECT legacy.id AS old_id, MIN(season.id) AS new_id
        FROM product_season legacy
        JOIN seasonality season ON season.name = legacy.name
        GROUP BY legacy.id
        """,
    )

    for table in tables:
        # Drop the foreign key to product_season: the ORM creates the one
        # to seasonality.
        openupgrade.logged_query(
            cr,
            f'ALTER TABLE "{table}" DROP CONSTRAINT IF EXISTS "{table}_season_id_fkey"',
        )
        openupgrade.logged_query(
            cr,
            f"""
            UPDATE "{table}" t
            SET season_id = map.new_id
            FROM product_season_map map
            WHERE t.season_id = map.old_id
            """,
        )

    # Also fill OCA's informative seasonality_ids of the templates
    if openupgrade.table_exists(cr, "product_template_seasonality_rel"):
        openupgrade.logged_query(
            cr,
            """
            INSERT INTO product_template_seasonality_rel
                (product_template_id, seasonality_id)
            SELECT id, season_id
            FROM product_template
            WHERE season_id IS NOT NULL
            ON CONFLICT DO NOTHING
            """,
        )
    cr.execute("DROP TABLE product_season_map")


def _points_to_product_season(cr, table):
    """Whether table.season_id still has its foreign key to product_season,
    i.e. its values are product.season ids that have to be moved."""
    if not openupgrade.column_exists(cr, table, "season_id"):
        return False
    cr.execute(
        """
        SELECT 1
        FROM pg_constraint con
        JOIN pg_attribute att
            ON att.attrelid = con.conrelid AND att.attnum = ANY(con.conkey)
        WHERE con.contype = 'f'
            AND con.conrelid = %s::regclass
            AND con.confrelid = 'product_season'::regclass
            AND att.attname = 'season_id'
        """,
        (table,),
    )
    return bool(cr.fetchone())


def prepare_product_code_sequences(cr):
    """The sequences of the product codes are shared by all the companies
    and have their own sequence code, so that they are told apart from the
    other sequences of products. Used on upgrade (18.0.1.0.0)."""
    if not openupgrade.column_exists(cr, "product_code", "sequence_id"):
        return
    openupgrade.logged_query(
        cr,
        """
        UPDATE ir_sequence seq
        SET company_id = NULL, code = 'product.code'
        WHERE seq.id IN (
            SELECT sequence_id FROM product_code WHERE sequence_id IS NOT NULL
        )
        """,
    )
