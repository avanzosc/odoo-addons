# Copyright 2026 Lucía Echeverría - AvanzOSC
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl.html).

from odoo import _, api, fields, models
from odoo.exceptions import UserError, ValidationError


class ProductCode(models.Model):
    _name = "product.code"
    _description = "Product Reference Coding"

    name = fields.Char(
        compute="_compute_prefix",
        search="_search_name",
        help="Prefix built from the brand, family, subfamily and season "
        "codes. New references use the prefix of the sequence: when they do "
        "not match, use 'Sync Sequence Prefix'.",
    )
    brand_id = fields.Many2one(comodel_name="product.brand")
    brand_code = fields.Char(string="Brand Code", related="brand_id.code")
    family_id = fields.Many2one(comodel_name="product.category")
    family_code = fields.Char(string="Family Code", related="family_id.code")
    sub_family_id = fields.Many2one(comodel_name="product.category", string="Subfamily")
    sub_family_code = fields.Char(string="Subfamily Code", related="sub_family_id.code")
    season_id = fields.Many2one(comodel_name="seasonality")
    season_code = fields.Char(string="Season Code", related="season_id.code")
    sequence_id = fields.Many2one(comodel_name="ir.sequence", readonly=True)
    sequence_prefix = fields.Char(related="sequence_id.prefix")
    prefix_mismatch = fields.Boolean(
        compute="_compute_prefix",
        search="_search_prefix_mismatch",
        help="The sequence prefix is not the prefix built from the codes.",
    )
    sequence_number_next = fields.Integer(
        string="Next Number",
        compute="_compute_sequence_number_next",
        inverse="_inverse_sequence_number_next",
        help="The next number that will be used to build a product "
        "reference for this combination of brand, family, subfamily and "
        "season.",
    )

    @api.constrains("brand_id", "family_id", "sub_family_id", "season_id")
    def _check_unique_combination(self):
        """One product code per combination of brand, family, subfamily and
        season, empty segments included (a SQL UNIQUE would not compare the
        NULL values)."""
        for code in self:
            duplicate = self.search(
                [
                    ("id", "!=", code.id),
                    ("brand_id", "=", code.brand_id.id),
                    ("family_id", "=", code.family_id.id),
                    ("sub_family_id", "=", code.sub_family_id.id),
                    ("season_id", "=", code.season_id.id),
                ],
                limit=1,
            )
            if duplicate:
                raise ValidationError(
                    _(
                        "There is already a product code (%(name)s) for this "
                        "brand, family, subfamily and season.",
                        name=duplicate.name,
                    )
                )

    @api.constrains("sequence_id")
    def _check_unique_sequence(self):
        for code in self:
            other = self.search(
                [("id", "!=", code.id), ("sequence_id", "=", code.sequence_id.id)],
                limit=1,
            )
            if other:
                raise ValidationError(
                    _(
                        "The sequence %(sequence)s is already used by the "
                        "product code %(code)s. Each product code needs its "
                        "own sequence.",
                        sequence=code.sequence_id.display_name,
                        code=other.display_name,
                    )
                )

    @api.depends(
        "brand_id",
        "brand_id.code",
        "family_id",
        "family_id.code",
        "sub_family_id",
        "sub_family_id.code",
        "season_id",
        "season_id.code",
        "sequence_id",
        "sequence_id.prefix",
    )
    def _compute_prefix(self):
        """Prefix built from the segment codes, and whether the sequence
        uses a different one."""
        for code in self:
            code.name = self._build_prefix(
                code.brand_id, code.family_id, code.sub_family_id, code.season_id
            )
            code.prefix_mismatch = bool(code.sequence_id) and (
                (code.sequence_id.prefix or "") != code.name
            )

    def _search_name(self, operator, value):
        """The prefix is built in Python (see _build_prefix), so the codes
        are filtered here: there are few of them, one per combination."""
        matching = self.search([]).filtered_domain([("name", operator, value)])
        return [("id", "in", matching.ids)]

    def _search_prefix_mismatch(self, operator, value):
        """The prefix is built in Python (see _build_prefix), so the codes
        are compared here: there are few of them, one per combination."""
        if operator not in ("=", "!="):
            raise UserError(_("Operation not supported"))
        mismatched = self.search([]).filtered("prefix_mismatch")
        if (operator == "=") == bool(value):
            return [("id", "in", mismatched.ids)]
        return [("id", "not in", mismatched.ids)]

    def action_sync_sequence_prefix(self):
        """Set the prefix built from the codes as the prefix of the
        sequence, so that new references use the current codes. The
        sequence name follows when it was the old prefix."""
        for code in self.filtered("prefix_mismatch"):
            prefix = self._build_prefix(
                code.brand_id, code.family_id, code.sub_family_id, code.season_id
            )
            sequence = code.sequence_id.sudo()
            vals = {"prefix": prefix}
            if sequence.name == sequence.prefix:
                vals["name"] = prefix
            sequence.write(vals)
        return True

    @api.depends("sequence_id.use_date_range", "sequence_id.number_next_actual")
    def _compute_sequence_number_next(self):
        for code in self:
            sequence = code.sequence_id._get_current_sequence()
            code.sequence_number_next = sequence.number_next_actual if sequence else 1

    def _inverse_sequence_number_next(self):
        for code in self:
            sequence = (
                code.sequence_id._get_current_sequence() if code.sequence_id else None
            )
            if sequence and code.sequence_number_next:
                sequence.sudo().number_next = code.sequence_number_next
                code.invalidate_recordset(["sequence_number_next"])

    @api.model
    def _build_prefix(self, brand, family, sub_family, season):
        """Brand, family and subfamily codes take 2 characters and the season
        one 3: shorter codes are padded with zeros on the left."""
        return "".join(
            [
                (brand.code or "").rjust(2, "0"),
                (family.code or "").rjust(2, "0"),
                (sub_family.code or "").rjust(2, "0"),
                (season.code or "").rjust(3, "0"),
            ]
        )

    @api.model_create_multi
    def create(self, vals_list):
        vals_list = [dict(vals) for vals in vals_list]
        prefixes = {}
        for index, vals in enumerate(vals_list):
            vals.pop("name", None)
            if vals.get("sequence_id"):
                continue
            brand = self.env["product.brand"].browse(vals.get("brand_id"))
            family = self.env["product.category"].browse(vals.get("family_id"))
            sub_family = self.env["product.category"].browse(vals.get("sub_family_id"))
            season = self.env["seasonality"].browse(vals.get("season_id"))
            prefixes[index] = self._build_prefix(brand, family, sub_family, season)

        if prefixes:
            # Reuse the sequences named after the prefix that no product
            # code uses (e.g. left by a deleted code), never a used one.
            sequence_model = self.env["ir.sequence"].sudo()
            candidates = sequence_model.search(
                [
                    ("code", "=", "product.product"),
                    ("name", "in", list(set(prefixes.values()))),
                ]
            )
            used = (
                self.sudo().search([("sequence_id", "in", candidates.ids)]).sequence_id
            )
            free = {}
            for sequence in candidates - used:
                free.setdefault(sequence.name, sequence)
            for index, prefix in prefixes.items():
                sequence = free.pop(prefix, None) or sequence_model.create(
                    {
                        "name": prefix,
                        "code": "product.product",
                        "implementation": "no_gap",
                        "prefix": prefix,
                        "padding": 3,
                        "use_date_range": False,
                    }
                )
                vals_list[index]["sequence_id"] = sequence.id
        return super().create(vals_list)
