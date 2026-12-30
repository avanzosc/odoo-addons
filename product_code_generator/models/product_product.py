# Copyright 2026 Lucía Echeverría - AvanzOSC
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl.html).

from odoo import models


class ProductProduct(models.Model):
    _inherit = "product.product"

    def generate_code(self):
        product_code = self.env["product.code"]
        for product in self:
            if not product.default_code:
                prefix = product_code._build_prefix(
                    product.product_brand_id,
                    product.family_id,
                    product.sub_family_id,
                    product.season_id,
                )
                code = product_code.search([("name", "=", prefix)], limit=1)
                if not code:
                    code = product_code.create(
                        {
                            "brand_id": product.product_brand_id.id,
                            "family_id": product.family_id.id,
                            "sub_family_id": product.sub_family_id.id,
                            "season_id": product.season_id.id,
                        }
                    )
                product.default_code = code.sequence_id.next_by_id()
