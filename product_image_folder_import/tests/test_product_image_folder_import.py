# Copyright 2026 AvanzOSC
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl.html).
import base64
import tempfile
from pathlib import Path

from odoo.tests import tagged
from odoo.tests.common import TransactionCase

# 1x1 PNG
PNG = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGA"
    "hKmMIQAAAABJRU5ErkJggg=="
)
BARCODE = "8433975465970"


@tagged("post_install", "-at_install")
class TestProductImageFolderImport(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.product = cls.env["product.product"].create(
            {"name": "Surfskate Arica", "barcode": BARCODE}
        )
        cls.tmpdir = tempfile.TemporaryDirectory()
        cls.folder = Path(cls.tmpdir.name)
        prefix = f"YOW - Surfskate Complete - Arica - 10.5 x 33 - {BARCODE}"
        for number in ("01", "02", "03"):
            (cls.folder / f"{prefix} - {number}.png").write_bytes(PNG)
        (cls.folder / "image_rename.csv").write_text("product_number\n")
        (cls.folder / "generate_images_csv.py").write_text("print(1)\n")
        (cls.folder / "Other - 1111111111111 - 01.png").write_bytes(PNG)

    @classmethod
    def tearDownClass(cls):
        cls.tmpdir.cleanup()
        super().tearDownClass()

    def test_import_images(self):
        result = self.env["product.product"]._import_images_from_folder(
            str(self.folder)
        )
        self.assertEqual(result["images"], 3)
        self.assertEqual(result["products"], 1)
        self.assertEqual(result["not_found"], ["1111111111111"])
        self.assertFalse(result["errors"])
        self.assertTrue(self.product.image_1920)
        self.assertTrue(self.product.folder_main_image_name.endswith(" - 01"))
        extra = self.product.product_variant_image_ids
        self.assertEqual(len(extra), 2)
        self.assertEqual(extra.mapped("sequence"), [2, 3])
        self.assertEqual(extra.product_tmpl_id, self.product.product_tmpl_id)

    def test_import_skips_existing_names(self):
        model = self.env["product.product"]
        model._import_images_from_folder(str(self.folder))
        result = model._import_images_from_folder(str(self.folder))
        self.assertEqual(result["images"], 0)
        self.assertEqual(result["skipped"], 3)
        self.assertEqual(len(self.product.product_variant_image_ids), 2)

    def test_import_does_not_replace_renamed_main_image(self):
        model = self.env["product.product"]
        model._import_images_from_folder(str(self.folder))
        main_name = self.product.folder_main_image_name
        renamed = self.folder / f"Renamed - {BARCODE} - 01.png"
        renamed.write_bytes(PNG)
        try:
            result = model._import_images_from_folder(str(self.folder))
        finally:
            renamed.unlink()
        self.assertEqual(result["images"], 0)
        self.assertEqual(result["skipped"], 4)
        self.assertEqual(self.product.folder_main_image_name, main_name)

    def test_import_reloads_removed_main_image(self):
        model = self.env["product.product"]
        model._import_images_from_folder(str(self.folder))
        self.product.image_1920 = False
        self.assertFalse(self.product.image_1920)
        result = model._import_images_from_folder(str(self.folder))
        self.assertEqual(result["images"], 1)
        self.assertEqual(result["skipped"], 2)
        self.assertTrue(self.product.image_1920)
        self.assertEqual(len(self.product.product_variant_image_ids), 2)

    def test_import_failed_image_not_counted(self):
        invalid = self.folder / f"Invalid - {BARCODE} - 04.png"
        invalid.write_bytes(b"not an image")
        try:
            result = self.env["product.product"]._import_images_from_folder(
                str(self.folder)
            )
        finally:
            invalid.unlink()
        self.assertEqual(result["images"], 3)
        self.assertEqual(len(result["errors"]), 1)
        self.assertEqual(len(self.product.product_variant_image_ids), 2)
