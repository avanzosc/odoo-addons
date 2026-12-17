# Copyright 2026 Oihane Crucelaegui - AvanzOSC
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl.html).
import logging

from openupgradelib import openupgrade

_logger = logging.getLogger(__name__)


@openupgrade.migrate()
def migrate(env, version):
    if openupgrade.table_exists(env.cr, "product_code"):
        _remove_duplicate_product_codes(env.cr)


def _remove_duplicate_product_codes(cr):
    """Keep one product.code per combination of brand, family, subfamily
    and season (empty segments included): the one whose sequence is
    furthest ahead, so no reference is reused."""
    cr.execute(
        """
        SELECT pc.id
        FROM (
            SELECT pc.id, ROW_NUMBER() OVER (
                PARTITION BY pc.brand_id, pc.family_id, pc.sub_family_id,
                    pc.season_id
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
        "Removing %s product.code records (ids %s) that repeat the brand, "
        "family, subfamily and season of another one",
        len(duplicate_ids),
        duplicate_ids,
    )
    openupgrade.logged_query(
        cr,
        "DELETE FROM product_code WHERE id IN %s",
        (tuple(duplicate_ids),),
    )
