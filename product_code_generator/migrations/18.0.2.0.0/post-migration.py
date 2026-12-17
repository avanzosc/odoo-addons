# Copyright 2026 Oihane Crucelaegui - AvanzOSC
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl.html).
import logging

from openupgradelib import openupgrade

_logger = logging.getLogger(__name__)


@openupgrade.migrate()
def migrate(env, version):
    _split_shared_sequences(env)
    _log_repeated_codes(env)


def _split_shared_sequences(env):
    """Each product.code needs its own sequence. The codes that shared one
    (the old module reused the sequence named after the prefix) get a copy
    that goes on from the same number, so no old reference is repeated."""
    env.cr.execute(
        """
        SELECT sequence_id, ARRAY_AGG(id ORDER BY id)
        FROM product_code
        GROUP BY sequence_id
        HAVING COUNT(*) > 1
        """
    )
    for sequence_id, code_ids in env.cr.fetchall():
        sequence = env["ir.sequence"].browse(sequence_id)
        codes = env["product.code"].browse(code_ids[1:])
        for code in codes:
            code.sequence_id = sequence.copy(
                {"number_next": sequence.number_next_actual}
            )
        _logger.warning(
            "The product codes %s shared the sequence %s with the product "
            "code %s: they now have their own copies. They build the same "
            "prefix, so change their brand, family, subfamily or season codes "
            "and sync their sequence prefix.",
            codes.mapped("display_name"),
            sequence.display_name,
            env["product.code"].browse(code_ids[0]).display_name,
        )


def _log_repeated_codes(env):
    """The codes are now unique (see _check_code_unique), but the existing
    ones are not checked until they are changed: list the repeated ones."""
    queries = {
        "product.brand": (
            "SELECT code, ARRAY_AGG(id) FROM product_brand "
            "WHERE code != '00' GROUP BY code HAVING COUNT(*) > 1"
        ),
        "seasonality": (
            "SELECT code, ARRAY_AGG(id) FROM seasonality "
            "WHERE code != '000' GROUP BY code HAVING COUNT(*) > 1"
        ),
        "product.category": (
            "SELECT code, ARRAY_AGG(id) FROM product_category "
            "WHERE code != '00' GROUP BY parent_id, code HAVING COUNT(*) > 1"
        ),
    }
    env.cr.execute("SELECT ARRAY_AGG(id) FROM product_brand WHERE LENGTH(code) != 2")
    short_ids = env.cr.fetchone()[0]
    if short_ids:
        _logger.warning(
            "product.brand records %s have a code that does not have 2 "
            "characters: change it.",
            env["product.brand"].browse(short_ids).mapped("display_name"),
        )
    for model, query in queries.items():
        env.cr.execute(query)
        for code, record_ids in env.cr.fetchall():
            _logger.warning(
                "%s records %s share the code %s: give them different codes.",
                model,
                env[model].browse(record_ids).mapped("display_name"),
                code,
            )
