# Copyright 2026 Oihane Crucelaegui - AvanzOSC
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl.html).

from odoo.exceptions import UserError, ValidationError
from odoo.tests import Form, tagged
from odoo.tests.common import TransactionCase


@tagged("post_install", "-at_install")
class TestProductCodeSegments(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.code_model = cls.env["product.code"]
        cls.brand = cls.env["product.brand"].create(
            {
                "name": "Test Brand",
                "code": "07",
            }
        )
        cls.family = cls.env["product.category"].create(
            {
                "name": "Test Family",
                "code": "FA",
            }
        )
        cls.subfamily = cls.env["product.category"].create(
            {
                "name": "Test Subfamily",
                "parent_id": cls.family.id,
                "code": "05",
            }
        )
        cls.season = cls.env["seasonality"].create(
            {
                "name": "Spring Test",
                "code": "1",
            }
        )

    def test_season_codes_are_zero_padded(self):
        self.assertEqual(self.season.code, "001")
        season = self.env["seasonality"].create({"name": "Autumn", "code": "12"})
        self.assertEqual(season.code, "012")

    def test_brand_code_is_filled_from_name(self):
        with Form(self.env["product.brand"]) as brand_form:
            brand_form.name = "No Code Brand"
            self.assertEqual(brand_form.code, "No")
            brand_form.name = "Renamed"
            self.assertEqual(brand_form.code, "No")
        with Form(self.env["product.brand"]) as brand_form:
            brand_form.name = "5"
            self.assertEqual(brand_form.code, "05")
        with Form(self.env["product.brand"]) as brand_form:
            brand_form.code = "99"
            brand_form.name = "Given code"
            self.assertEqual(brand_form.code, "99")

    def test_brand_code_is_zero_padded(self):
        brand = self.env["product.brand"].create({"name": "Short code", "code": "3"})
        self.assertEqual(brand.code, "03")
        brand.write({"code": "4"})
        self.assertEqual(brand.code, "04")
        no_code = self.env["product.brand"].create({"name": "No Code Brand"})
        self.assertEqual(no_code.code, "00")

    def test_brand_code_too_long_raises(self):
        with self.assertRaises(ValidationError):
            self.env["product.brand"].create({"name": "Long Code Brand", "code": "123"})
        with self.assertRaises(ValidationError):
            self.brand.write({"code": "123"})

    def test_category_code_too_long_raises(self):
        with self.assertRaises(ValidationError):
            self.env["product.category"].create(
                {"name": "Long Code Family", "code": "123"}
            )
        with self.assertRaises(ValidationError):
            self.family.write({"code": "123"})

    def test_season_code_too_long_raises(self):
        with self.assertRaises(ValidationError):
            self.env["seasonality"].create({"name": "Long Code Season", "code": "1234"})
        with self.assertRaises(ValidationError):
            self.season.write({"code": "1234"})

    def test_category_code_is_filled_from_name(self):
        category = self.env["product.category"].create({"name": "No code"})
        self.assertEqual(category.code, "00")
        with Form(self.env["product.category"]) as category_form:
            category_form.name = "5"
            self.assertEqual(category_form.code, "05")
            category_form.name = "Renamed"
            self.assertEqual(category_form.code, "05")
        with Form(self.env["product.category"]) as category_form:
            category_form.code = "9"
            category_form.name = "Given code"
            self.assertEqual(category_form.code, "9")

    def test_season_code_is_filled_from_name(self):
        with Form(self.env["seasonality"]) as season_form:
            season_form.name = "25"
            self.assertEqual(season_form.code, "025")
            season_form.name = "Renamed"
            self.assertEqual(season_form.code, "025")
        with Form(self.env["seasonality"]) as season_form:
            season_form.code = "999"
            season_form.name = "Given code"
            self.assertEqual(season_form.code, "999")

    def test_writing_category_code_pads_it(self):
        self.family.code = "9"
        self.assertEqual(self.family.code, "09")

    def test_writing_season_code_pads_it(self):
        self.season.code = "6"
        self.assertEqual(self.season.code, "006")

    def test_build_prefix_with_segments_and_without_them(self):
        prefix = self.code_model._build_prefix(
            self.brand, self.family, self.subfamily, self.season
        )
        self.assertEqual(prefix, "07FA05001")

        empty_prefix = self.code_model._build_prefix(
            self.env["product.brand"],
            self.env["product.category"],
            self.env["product.category"],
            self.env["seasonality"],
        )
        self.assertEqual(empty_prefix, "000000000")

    def test_code_create_builds_sequence_and_rejects_duplicates(self):
        vals = {
            "brand_id": self.brand.id,
            "family_id": self.family.id,
            "sub_family_id": self.subfamily.id,
            "season_id": self.season.id,
        }
        first = self.code_model.create(dict(vals))
        self.assertEqual(first.name, "07FA05001")
        self.assertEqual(first.sequence_id.name, "07FA05001")
        self.assertEqual(first.sequence_id.code, "product.code")
        self.assertFalse(first.sequence_id.company_id)
        self.assertEqual(first.sequence_id.implementation, "no_gap")
        self.assertEqual(first.sequence_id.padding, 3)
        self.assertFalse(first.sequence_id.use_date_range)

        with self.assertRaises(ValidationError), self.env.cr.savepoint():
            self.code_model.create(dict(vals))

    def _create_code(self, **extra):
        vals = {
            "brand_id": self.brand.id,
            "family_id": self.family.id,
            "sub_family_id": self.subfamily.id,
            "season_id": self.season.id,
        }
        vals.update(extra)
        return self.code_model.create(vals)

    def test_prefix_change_is_flagged_and_synced_on_demand(self):
        code = self._create_code()
        self.assertEqual(code.name, "07FA05001")
        self.assertFalse(code.prefix_mismatch)

        self.season.code = "2"
        self.assertEqual(code.name, "07FA05002")
        self.assertEqual(code.sequence_prefix, "07FA05001")
        self.assertTrue(code.prefix_mismatch)

        old_sequence = code.sequence_id
        code.action_sync_sequence_prefix()
        self.assertFalse(code.prefix_mismatch)
        self.assertNotEqual(code.sequence_id, old_sequence)
        self.assertEqual(old_sequence.prefix, "07FA05001")
        self.assertEqual(code.sequence_id.prefix, "07FA05002")
        self.assertEqual(code.sequence_id.next_by_id(), "07FA05002001")

    def test_sync_reuses_the_sequence_with_the_new_prefix(self):
        code = self._create_code()
        other_season = self.env["seasonality"].create(
            {"name": "Other season", "code": "002"}
        )
        other = self._create_code(season_id=other_season.id)
        other.sequence_number_next = 7
        other_season.code = "003"
        self.season.code = "002"
        # code now builds the prefix of the other code's sequence
        self.assertEqual(code.name, other.sequence_prefix)
        self.assertTrue(code.prefix_mismatch)
        code.action_sync_sequence_prefix()
        self.assertEqual(code.sequence_id, other.sequence_id)
        self.assertEqual(code.sequence_id.next_by_id(), "07FA05002007")

    def test_sync_uses_the_sequence_furthest_ahead(self):
        code = self._create_code()
        sequence_vals = {
            "code": "product.code",
            "company_id": False,
            "prefix": "07FA05002",
        }
        behind = self.env["ir.sequence"].create(
            dict(sequence_vals, name="Behind", number_next=3)
        )
        ahead = self.env["ir.sequence"].create(
            dict(sequence_vals, name="Ahead", number_next=9)
        )
        self.season.code = "2"
        code.action_sync_sequence_prefix()
        self.assertEqual(code.sequence_id, ahead)
        self.assertNotEqual(code.sequence_id, behind)

    def test_search_prefix_mismatch(self):
        code = self._create_code()
        search = self.code_model.search
        self.assertNotIn(code, search([("prefix_mismatch", "=", True)]))
        self.assertIn(code, search([("prefix_mismatch", "=", False)]))
        self.season.code = "2"
        self.assertIn(code, search([("prefix_mismatch", "=", True)]))
        self.assertNotIn(code, search([("prefix_mismatch", "!=", True)]))
        code.action_sync_sequence_prefix()
        self.assertNotIn(code, search([("prefix_mismatch", "=", True)]))

    def test_search_prefix_mismatch_rejects_other_operators(self):
        with self.assertRaises(UserError):
            self.code_model.search([("prefix_mismatch", ">", True)])

    def test_sequences_of_other_codes_or_companies_are_not_used(self):
        prefix = "07FA05001"
        other_code = self.env["ir.sequence"].create(
            {"name": prefix, "code": "product.product", "prefix": prefix}
        )
        company_sequence = self.env["ir.sequence"].create(
            {
                "name": prefix,
                "code": "product.code",
                "company_id": self.env.company.id,
                "prefix": prefix,
            }
        )
        sequence = self._create_code().sequence_id
        self.assertNotIn(sequence, other_code | company_sequence)
        self.assertEqual(sequence.code, "product.code")
        self.assertFalse(sequence.company_id)

    def test_sync_leaves_a_custom_sequence_untouched(self):
        sequence = self.env["ir.sequence"].create(
            {"name": "Custom sequence", "code": "product.product", "prefix": "X"}
        )
        code = self.code_model.create(
            {"sequence_id": sequence.id, "brand_id": self.brand.id}
        )
        self.assertEqual(code.name, "070000000")
        self.assertTrue(code.prefix_mismatch)
        code.action_sync_sequence_prefix()
        self.assertEqual(code.sequence_id.prefix, "070000000")
        self.assertEqual(sequence.prefix, "X")
        self.assertEqual(sequence.name, "Custom sequence")

    def test_same_prefix_from_other_segments_shares_the_sequence(self):
        # A brand with the default code builds the same prefix as no brand
        brand = self.env["product.brand"].create(
            {"name": "Default code brand", "code": "00"}
        )
        first = self._create_code(brand_id=False)
        second = self._create_code(brand_id=brand.id)
        self.assertEqual(second.sequence_id, first.sequence_id)
        references = {
            first.sequence_id.next_by_id(),
            second.sequence_id.next_by_id(),
        }
        self.assertEqual(references, {"00FA05001001", "00FA05001002"})

    def test_codes_created_together_share_the_sequence(self):
        brand = self.env["product.brand"].create(
            {"name": "Default code brand", "code": "00"}
        )
        codes = self.code_model.create(
            [
                {"season_id": self.season.id},
                {"brand_id": brand.id, "season_id": self.season.id},
            ]
        )
        self.assertEqual(len(codes.sequence_id), 1)

    def test_seasons_with_the_same_code_share_the_sequence(self):
        season = self.env["seasonality"].create({"name": "Same code", "code": "1"})
        first = self._create_code()
        second = self._create_code(season_id=season.id)
        self.assertEqual(second.name, first.name)
        self.assertEqual(second.sequence_id, first.sequence_id)

    def test_default_codes_can_be_repeated(self):
        brands = self.env["product.brand"].create(
            [
                {"name": "No code 1", "code": "00"},
                {"name": "No code 2", "code": "00"},
            ]
        )
        self.assertEqual(brands.mapped("code"), ["00", "00"])
        seasons = self.env["seasonality"].create(
            [{"name": "No code 1"}, {"name": "No code 2"}]
        )
        self.assertEqual(seasons.mapped("code"), ["000", "000"])
        categories = self.env["product.category"].create(
            [
                {"name": "No code 1", "code": "00", "parent_id": self.family.id},
                {"name": "No code 2", "code": "00", "parent_id": self.family.id},
            ]
        )
        self.assertEqual(categories.mapped("code"), ["00", "00"])

    def test_sequence_of_a_deleted_code_is_reused(self):
        code = self._create_code()
        sequence = code.sequence_id
        code.unlink()
        self.assertEqual(self._create_code().sequence_id, sequence)

    def test_sequence_number_next_inverse_updates_sequence(self):
        code = self.code_model.create(
            {
                "brand_id": self.brand.id,
                "family_id": self.family.id,
                "sub_family_id": self.subfamily.id,
                "season_id": self.season.id,
            }
        )
        code.sequence_number_next = 25
        self.assertEqual(code.sequence_id.number_next_actual, 25)
        self.assertEqual(code.sequence_number_next, 25)

    def test_onchange_family_sets_category(self):
        template = self.env["product.template"].new(
            {
                "family_id": self.family.id,
                "sub_family_id": self.subfamily.id,
            }
        )
        template._onchange_family()
        self.assertEqual(template.categ_id, self.subfamily)

        template.sub_family_id = False
        template._onchange_family()
        self.assertEqual(template.categ_id, self.family)
