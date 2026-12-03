# Copyright 2026 Oihane Crucelaegui - AvanzOSC
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl.html).
import logging

from openupgradelib import openupgrade

_logger = logging.getLogger(__name__)

SEGMENTS = [
    # (alias, table, product_code column, default code)
    ("brand", "product_brand", "brand_id", "00"),
    ("family", "product_category", "family_id", "00"),
    ("sub_family", "product_category", "sub_family_id", "00"),
    ("season", "seasonality", "season_id", "000"),
]


@openupgrade.migrate()
def migrate(env, version):
    cr = env.cr
    if not openupgrade.table_exists(cr, "product_code"):
        return
    _recompute_product_code_names(cr)
    _remove_duplicate_product_codes(cr)
    _rename_sequences(cr)


def _recompute_product_code_names(cr):
    """`name` becomes a stored compute built from the segment codes: set it
    to its computed value now. The old names are kept in a temporary table
    for _rename_sequences."""
    parts = []
    joins = []
    for alias, table, column, default in SEGMENTS:
        if openupgrade.column_exists(
            cr, "product_code", column
        ) and openupgrade.column_exists(cr, table, "code"):
            parts.append(f"COALESCE(NULLIF({alias}.code, ''), '{default}')")
            joins.append(f"LEFT JOIN {table} {alias} ON {alias}.id = pc.{column}")
        else:
            parts.append(f"'{default}'")
    openupgrade.logged_query(
        cr,
        f"""
        CREATE TEMPORARY TABLE product_code_new_name AS
        SELECT pc.id, pc.name AS old_name, pc.sequence_id,
            {" || ".join(parts)} AS new_name
        FROM product_code pc
        {" ".join(joins)}
        """,
    )
    openupgrade.logged_query(
        cr,
        """
        UPDATE product_code pc
        SET name = nn.new_name
        FROM product_code_new_name nn
        WHERE pc.id = nn.id
            AND pc.name IS DISTINCT FROM nn.new_name
        """,
    )


def _remove_duplicate_product_codes(cr):
    """Keep one product.code per name, so that UNIQUE(name) can be added:
    the one whose sequence is furthest ahead, so no reference is reused."""
    cr.execute(
        """
        SELECT pc.id
        FROM (
            SELECT pc.id, ROW_NUMBER() OVER (
                PARTITION BY pc.name
                ORDER BY seq.number_next DESC NULLS LAST, pc.id
            ) AS position
            FROM product_code pc
            LEFT JOIN ir_sequence seq ON seq.id = pc.sequence_id
        ) pc
        WHERE pc.position > 1
        """
    )
    duplicate_ids = [row[0] for row in cr.fetchall()]
    if not duplicate_ids:
        return
    _logger.warning(
        "Removing %s duplicate product.code records (ids %s) before adding "
        "the UNIQUE(name) constraint",
        len(duplicate_ids),
        duplicate_ids,
    )
    openupgrade.logged_query(
        cr,
        "DELETE FROM product_code WHERE id IN %s",
        (tuple(duplicate_ids),),
    )


def _rename_sequences(cr):
    """Rename the sequences built from the old name of the codes that are
    kept, so that new references use the current segment codes."""
    openupgrade.logged_query(
        cr,
        """
        UPDATE ir_sequence seq
        SET prefix = nn.new_name, name = nn.new_name
        FROM product_code_new_name nn
        JOIN product_code pc ON pc.id = nn.id
        WHERE seq.id = nn.sequence_id
            AND seq.prefix = seq.name
            AND seq.prefix = nn.old_name
            AND nn.old_name IS DISTINCT FROM nn.new_name
        """,
    )
    cr.execute("DROP TABLE product_code_new_name")
