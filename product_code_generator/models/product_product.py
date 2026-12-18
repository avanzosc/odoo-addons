# Copyright 2026 Lucía Echeverría - AvanzOSC
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl.html).

from odoo import models


class ProductProduct(models.Model):
    _inherit = "product.product"

    def generate_code(self):
        for product in self:
            if not product.default_code:
                product.default_code = product._get_next_default_code()

    def _get_product_code(self):
        """The product.code of the product's brand, family, subfamily and
        season, created if it does not exist yet."""
        self.ensure_one()
        product_code = self.env["product.code"]
        code = product_code.search(
            [
                ("brand_id", "=", self.product_brand_id.id),
                ("family_id", "=", self.family_id.id),
                ("sub_family_id", "=", self.sub_family_id.id),
                ("season_id", "=", self.season_id.id),
            ],
            limit=1,
        )
        if not code:
            code = product_code.create(
                {
                    "brand_id": self.product_brand_id.id,
                    "family_id": self.family_id.id,
                    "sub_family_id": self.sub_family_id.id,
                    "season_id": self.season_id.id,
                }
            )
        return code

    def _get_next_default_code(self):
        """Next reference of the product's sequence. Hook for other modules
        that need to change how the reference is built."""
        self.ensure_one()
        return self._get_product_code().sequence_id.next_by_id()
