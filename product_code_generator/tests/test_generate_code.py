# Copyright 2026 Oihane Crucelaegui - AvanzOSC
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl.html).

from odoo.tests import tagged
from odoo.tests.common import TransactionCase


@tagged("post_install", "-at_install")
class TestGenerateCode(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.prefix = "07FA05001"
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

    def _create_product(self, name, **extra):
        vals = {
            "name": name,
            "product_brand_id": self.brand.id,
            "family_id": self.family.id,
            "sub_family_id": self.subfamily.id,
            "season_id": self.season.id,
        }
        vals.update(extra)
        return self.env["product.product"].create(vals)

    def _expected_code(self, offset=0):
        code = self.env["product.code"].search([("name", "=", self.prefix)], limit=1)
        number = code.sequence_id.number_next_actual if code else 1
        return f"{self.prefix}{number + offset:03d}"

    def test_generate_code_creates_consecutive_references(self):
        first_expected = self._expected_code()
        second_expected = self._expected_code(offset=1)
        first = self._create_product("Product one")
        second = self._create_product("Product two")

        self.assertFalse(first.default_code)
        self.assertFalse(second.default_code)

        first.generate_code()
        second.generate_code()

        self.assertEqual(first.default_code, first_expected)
        self.assertEqual(second.default_code, second_expected)
        codes = self.env["product.code"].search([("name", "=", self.prefix)])
        self.assertEqual(len(codes), 1)

    def test_generate_code_keeps_existing_references(self):
        product = self._create_product("Manual reference", default_code="MANUAL-1")
        product.generate_code()
        self.assertEqual(product.default_code, "MANUAL-1")

    def test_generate_code_without_classification_uses_default_prefix(self):
        product = self.env["product.product"].create({"name": "No classification"})
        product.generate_code()
        self.assertTrue(product.default_code.startswith("000000000"))
        self.assertEqual(len(product.default_code), 12)

    def test_generate_code_from_template_updates_all_variants(self):
        attribute = self.env["product.attribute"].create({"name": "Test Colour"})
        red = self.env["product.attribute.value"].create(
            {"name": "Red", "attribute_id": attribute.id}
        )
        blue = self.env["product.attribute.value"].create(
            {"name": "Blue", "attribute_id": attribute.id}
        )
        template = self.env["product.template"].create(
            {
                "name": "Two colour template",
                "product_brand_id": self.brand.id,
                "family_id": self.family.id,
                "sub_family_id": self.subfamily.id,
                "season_id": self.season.id,
                "attribute_line_ids": [
                    (
                        0,
                        0,
                        {
                            "attribute_id": attribute.id,
                            "value_ids": [(6, 0, [red.id, blue.id])],
                        },
                    )
                ],
            }
        )
        variants = template.product_variant_ids
        self.assertEqual(len(variants), 2)
        expected = [self._expected_code(), self._expected_code(offset=1)]

        template.generate_code()

        self.assertEqual(sorted(variants.mapped("default_code")), sorted(expected))

    def test_variant_references_are_not_computed_from_mask(self):
        attribute = self.env["product.attribute"].create({"name": "Mask Colour"})
        # With product_variant_default_code, give the values a code so that
        # it can build a reference from the mask:
        # {"name": "Red", "code": "r", "attribute_id": attribute.id}
        # {"name": "Blue", "code": "b", "attribute_id": attribute.id}
        red = self.env["product.attribute.value"].create(
            {"name": "Red", "attribute_id": attribute.id}
        )
        blue = self.env["product.attribute.value"].create(
            {"name": "Blue", "attribute_id": attribute.id}
        )
        template = self.env["product.template"].create(
            {
                "name": "Single variant first",
                "product_brand_id": self.brand.id,
                "family_id": self.family.id,
                "sub_family_id": self.subfamily.id,
                "season_id": self.season.id,
            }
        )
        template.generate_code()
        first_code = template.product_variant_ids.default_code
        self.assertTrue(first_code.startswith(self.prefix))
        # Only with product_variant_default_code:
        # self.assertTrue(template.product_variant_ids.manual_code)

        template.attribute_line_ids = [
            (
                0,
                0,
                {
                    "attribute_id": attribute.id,
                    "value_ids": [(6, 0, [red.id, blue.id])],
                },
            )
        ]
        variants = template.product_variant_ids
        self.assertEqual(len(variants), 2)
        for variant in variants:
            self.assertFalse(
                variant.default_code and variant.default_code.startswith(first_code)
            )
        template.generate_code()
        for variant in variants:
            self.assertTrue(variant.default_code.startswith(self.prefix))
            self.assertEqual(len(variant.default_code), len(self.prefix) + 3)
