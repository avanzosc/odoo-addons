# Copyright 2024 Berezi Amubieta - AvanzOSC
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl.html).

from odoo import api, fields, models

COMPOSITION_ATTRIBUTES = (
    ("Top", "T"),
    ("M2", "M2"),
    ("M3", "M3"),
    ("M4", "M4"),
    ("M5", "M5"),
    ("M6", "M6"),
    ("Bottom", "B"),
)


class InternalProductCategory(models.Model):
    _name = "internal.product.category"
    _description = "Internal Product Category"

    name = fields.Char(required=True)

    _sql_constraints = [
        (
            "internal_category_name_unique",
            "unique(name)",
            "Internal product category name must be unique.",
        )
    ]


class ProductSeries(models.Model):
    _name = "product.series"
    _description = "Product Series"

    name = fields.Char(required=True, index=True)

    _sql_constraints = [
        (
            "series_name_unique",
            "unique(name)",
            "Product series name must be unique.",
        )
    ]


class ResCompany(models.Model):
    _inherit = "res.company"

    include_attributes = fields.Boolean(string="Include attributes in the product code")


class ProductAttributeValue(models.Model):
    _inherit = "product.attribute.value"

    code = fields.Char()

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if not vals.get("code") and vals.get("name"):
                vals["code"] = vals["name"][:3]
        return super().create(vals_list)


class ProductTemplate(models.Model):
    _inherit = "product.template"

    internal_category_id = fields.Many2one(
        comodel_name="internal.product.category", string="Internal Category"
    )
    serie_id = fields.Many2one(comodel_name="product.series", string="Product serie")


class ProductProduct(models.Model):
    _inherit = "product.product"

    composition = fields.Char(
        compute="_compute_composition",
        store=True,
    )

    @api.depends(
        "product_template_attribute_value_ids.product_attribute_value_id",
        "product_template_attribute_value_ids.product_attribute_value_id.code",
    )
    def _compute_composition(self):
        attribute_obj = self.env["product.attribute"]
        attributes = {
            name: attribute_obj.search([("name", "=ilike", name)], limit=1)
            for name, __ in COMPOSITION_ATTRIBUTES
        }
        for product in self:
            values = (
                product.product_template_attribute_value_ids.product_attribute_value_id
            )
            composition_parts = []
            for attribute_name, prefix in COMPOSITION_ATTRIBUTES:
                value = values.filtered(
                    lambda attribute_value, name=attribute_name: (
                        attribute_value.attribute_id == attributes[name]
                    )
                )[:1]
                if value and value.code:
                    composition_parts.append(f"{prefix}{value.code[-2:]}")
            product.composition = "".join(composition_parts)

    def _get_next_default_code(self):
        """Companies that include attributes in the product code get the
        attributes code after the prefix (see ir.sequence)."""
        self.ensure_one()
        product = self.with_context(attributes_code=self._get_attributes_code())
        return super(ProductProduct, product)._get_next_default_code()

    def _get_attributes_code(self):
        self.ensure_one()
        attribute_values = (
            self.product_template_attribute_value_ids.product_attribute_value_id
        )
        attributes_code = "".join(
            (attribute.code or "000") for attribute in attribute_values[:3]
        )
        return attributes_code.ljust(9, "0")
