# Copyright 2026 Berezi Amubieta - AvanzOSC
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl.html).

import json
import logging

from odoo import _
from odoo.exceptions import UserError
from odoo.tools import SQL

_logger = logging.getLogger(__name__)

RULE_XMLID = "account_payment_mode.account_payment_mode_company_rule"
BRANCH_DOMAIN = "[('company_id', 'parent_of', company_ids)]"
ORIGINAL_DOMAIN = "[('company_id', 'in', company_ids)]"
PARTNER_FIELDS = ("supplier_payment_mode_id", "customer_payment_mode_id")


def _set_rule_domain(env, domain):
    # The rule is noupdate: it has to be changed by code.
    rule = env.ref(RULE_XMLID, raise_if_not_found=False)
    if rule:
        rule.domain_force = domain


def _convert_partner_payment_modes(cr):
    """Convert the partner payment modes to company dependent (jsonb) columns, as
    in OCA. Odoo cannot convert an integer column to a jsonb one.

    The payment mode of each partner is set for all the companies (only for its
    company if it has one): the payment mode of the parent company is used in the
    branches.
    """
    for column in PARTNER_FIELDS:
        cr.execute(
            """
            SELECT data_type FROM information_schema.columns
            WHERE table_name = 'res_partner' AND column_name = %s
            """,
            (column,),
        )
        row = cr.fetchone()
        if not row or row[0] != "integer":
            continue
        old_column = SQL.identifier(column)
        new_column = SQL.identifier(f"{column}_company")
        cr.execute(SQL("ALTER TABLE res_partner ADD COLUMN %s jsonb", new_column))
        cr.execute(
            SQL(
                """
                UPDATE res_partner AS p
                SET %(new)s = sub.value
                FROM (
                    SELECT p.id, jsonb_object_agg(c.id::text, p.%(old)s) AS value
                    FROM res_partner p
                    CROSS JOIN res_company c
                    WHERE p.%(old)s IS NOT NULL
                        AND (p.company_id IS NULL OR p.company_id = c.id)
                    GROUP BY p.id
                ) AS sub
                WHERE p.id = sub.id
                """,
                new=new_column,
                old=old_column,
            )
        )
        count = cr.rowcount
        cr.execute(SQL("ALTER TABLE res_partner DROP COLUMN %s", old_column))
        cr.execute(
            SQL(
                "ALTER TABLE res_partner RENAME COLUMN %s TO %s",
                new_column,
                old_column,
            )
        )
        _logger.info(
            "res_partner.%s converted to company dependent: %s partners.",
            column,
            count,
        )


def _unify_partner_payment_modes(env):
    """Set the same payment mode of each partner in a parent company and all its
    branches: the one of the parent company or, if it has none, the only one of
    the branches. Partners with different payment modes in the branches and none
    in the parent company are not changed."""
    cr = env.cr
    cr.execute("SELECT id, company_id FROM account_payment_mode")
    mode_companies = dict(cr.fetchall())
    Company = env["res.company"].sudo()
    for root in Company.search([("parent_id", "=", False)]):
        family = Company.search([("id", "child_of", root.id)])
        for column in PARTNER_FIELDS:
            cr.execute(
                SQL(
                    "SELECT id, company_id, %s FROM res_partner WHERE %s IS NOT NULL",
                    SQL.identifier(column),
                    SQL.identifier(column),
                )
            )
            count = 0
            for partner_id, partner_company_id, values in cr.fetchall():
                if not isinstance(values, dict):
                    continue
                family_values = {
                    int(company_id): mode_id
                    for company_id, mode_id in values.items()
                    if mode_id and int(company_id) in family.ids
                }
                if not family_values:
                    continue
                mode_id = family_values.get(root.id)
                if not mode_id:
                    if len(set(family_values.values())) > 1:
                        _logger.warning(
                            "Partner %s has different %s in the branches of %s: "
                            "not changed.",
                            partner_id,
                            column,
                            root.name,
                        )
                        continue
                    mode_id = next(iter(family_values.values()))
                mode_company = Company.browse(mode_companies.get(mode_id))
                new_values = dict(values)
                for company in family:
                    if partner_company_id and partner_company_id != company.id:
                        continue
                    if mode_company in company.parent_ids:
                        new_values[str(company.id)] = mode_id
                if new_values != values:
                    cr.execute(
                        SQL(
                            "UPDATE res_partner SET %s = %s WHERE id = %s",
                            SQL.identifier(column),
                            json.dumps(new_values),
                            partner_id,
                        )
                    )
                    count += 1
            _logger.info(
                "res_partner.%s unified in %s and its branches: %s partners.",
                column,
                root.name,
                count,
            )
    env.invalidate_all()


def _is_partner_payment_mode_company_dependent(env):
    """Return whether account_payment_partner itself (without this module)
    defines the partner payment modes as company dependent, as OCA does."""
    for cls in type(env["res.partner"]).mro():
        if getattr(cls, "_module", None) != "account_payment_partner":
            continue
        field = cls.__dict__.get("customer_payment_mode_id")
        if field is not None:
            return bool(field._args__.get("company_dependent"))
    return False


def pre_init_hook(env):
    _convert_partner_payment_modes(env.cr)


def post_init_hook(env):
    """The branches can read the payment modes of their parent companies, as with
    the journals."""
    _set_rule_domain(env, BRANCH_DOMAIN)
    _unify_partner_payment_modes(env)


def uninstall_hook(env):
    # Without this module, a version of account_payment_partner where the partner
    # payment modes are not company dependent cannot read them.
    if not _is_partner_payment_mode_company_dependent(env):
        raise UserError(
            _(
                "This module cannot be uninstalled until the OCA version of the "
                "module account_payment_partner is installed: the payment modes "
                "of the partners are stored by company."
            )
        )
    _set_rule_domain(env, ORIGINAL_DOMAIN)
