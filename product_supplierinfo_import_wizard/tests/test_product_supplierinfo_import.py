import base64
import csv
from io import StringIO

from odoo import fields
from odoo.exceptions import ValidationError
from odoo.tests.common import TransactionCase


class TestProductSupplierinfoImport(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        Partner = cls.env["res.partner"]
        partner = Partner.search([("name", "=", "Test Supplier")], limit=1)
        if not partner:
            partner = Partner.search([], limit=1)
            partner.write({"name": "Test Supplier"})
        cls.supplier = partner
        cls.product_template = cls.env["product.template"].create(
            {
                "name": "Test Product",
                "default_code": "TST001",
                "company_id": cls.env.company.id,
            }
        )
        cls.currency_usd = cls.env.ref("base.USD")

    def _create_wizard(self, values=None):
        vals = {
            "company_id": self.env.company.id,
        }
        if values:
            vals.update(values)
        return self.env["product.supplierinfo.import"].create(vals)

    def _create_wizard_with_csv(self, rows, fieldnames=None):
        if not fieldnames:
            fieldnames = [
                "Vendor",
                "Product Template",
                "Internal Reference",
                "Barcode",
                "Vendor Product Name",
                "Vendor Product Code",
                "Sequence",
                "Currency",
                "Quantity",
                "Start Date",
                "End Date",
                "Price",
                "Discount",
                "Delivery Lead Time",
            ]
        output = StringIO()
        writer = csv.DictWriter(output, fieldnames=fieldnames)
        writer.writeheader()
        for row in rows:
            writer.writerow(row)
        csv_content = output.getvalue()
        return self._create_wizard(
            {
                "data": base64.b64encode(csv_content.encode()),
                "filename": "test_import.csv",
            }
        )

    def _create_line(self, values=None):
        wizard = self._create_wizard()
        vals = {
            "import_id": wizard.id,
            "product_code": "TST001",
            "product_name": "Test Product",
            "supplier_name": "Test Supplier",
            "currency_code": "USD",
            "price": 10.0,
            "min_qty": 1.0,
            "delay": 5,
            "sequence": 1,
        }
        if values:
            vals.update(values)
        line = self.env["product.supplierinfo.import.line"].create(vals)
        return line, wizard

    def _create_supplierinfo(self, values=None):
        vals = {
            "partner_id": self.supplier.id,
            "product_tmpl_id": self.product_template.id,
        }
        if values:
            vals.update(values)
        return self.env["product.supplierinfo"].create(vals)

    # === Wizard-level tests ===

    def test_get_line_values_full(self):
        wizard = self._create_wizard()
        row_values = {
            "Product Template": "Test Product",
            "Internal Reference": "TST001",
            "Vendor": "Test Supplier",
            "Vendor Product Name": "Vendor Name",
            "Vendor Product Code": "VENDOR001",
            "Sequence": "5",
            "Currency": "USD",
            "Quantity": "2",
            "Start Date": "2024-01-01",
            "End Date": "2024-12-31",
            "Price": "25.50",
            "Delivery Lead Time": "3",
        }
        result = wizard._get_line_values(row_values=row_values)
        self.assertEqual(result["product_code"], "TST001")
        self.assertEqual(result["product_name"], "Test Product")
        self.assertEqual(result["supplier_name"], "Test Supplier")
        self.assertEqual(result["supplier_product_name"], "Vendor Name")
        self.assertEqual(result["supplier_product_code"], "VENDOR001")
        self.assertEqual(result["sequence"], 5)
        self.assertEqual(result["currency_code"], "USD")
        self.assertEqual(result["min_qty"], 2)
        self.assertEqual(result["price"], 25.50)
        self.assertEqual(result["delay"], 3)
        self.assertEqual(result["state"], "2validate")
        self.assertFalse(result["log_info"])

    def test_get_line_values_no_product(self):
        wizard = self._create_wizard()
        row_values = {
            "Product Template": "",
            "Internal Reference": "",
            "Vendor": "Test Supplier",
        }
        result = wizard._get_line_values(row_values=row_values)
        self.assertEqual(result, {})

    def test_required_columns(self):
        wizard = self._create_wizard()
        columns = wizard._get_required_columns()
        self.assertEqual(len(columns), 1)
        self.assertIn("Product Template", columns[0])
        self.assertIn("Internal Reference", columns[0])
        # No repeated names when the user language is English
        self.assertEqual(len(columns[0]), len(set(columns[0])))

    def test_check_header_one_product_column_is_enough(self):
        wizard = self._create_wizard()
        self.assertTrue(wizard._check_header(["Vendor", "Internal Reference"]))
        self.assertTrue(wizard._check_header(["Vendor", "Product Template"]))

    def test_import_csv_wrong_header(self):
        rows = [
            {"Vendor": "Test Supplier", "Product": "Test Product", "Price": "5"},
        ]
        wizard = self._create_wizard_with_csv(
            rows, fieldnames=["Vendor", "Product", "Price"]
        )
        with self.assertRaises(ValidationError) as error:
            wizard.action_import_file()
        self.assertIn("Product Template", str(error.exception))
        self.assertIn("Internal Reference", str(error.exception))
        self.assertFalse(wizard.import_line_ids)

    def test_import_csv_header_only_internal_reference(self):
        rows = [
            {"Vendor": "Test Supplier", "Internal Reference": "TST001"},
        ]
        wizard = self._create_wizard_with_csv(
            rows, fieldnames=["Vendor", "Internal Reference"]
        )
        wizard.action_import_file()
        self.assertEqual(len(wizard.import_line_ids), 1)
        self.assertEqual(wizard.import_line_ids.product_code, "TST001")

    def test_import_csv_empty_product_row_skipped(self):
        rows = [
            {"Vendor": "Test Supplier", "Product Template": "Test Product"},
            {"Vendor": "Test Supplier", "Product Template": ""},
        ]
        wizard = self._create_wizard_with_csv(
            rows, fieldnames=["Vendor", "Product Template"]
        )
        wizard.action_import_file()
        self.assertEqual(len(wizard.import_line_ids), 1)
        self.assertEqual(wizard.import_line_ids.product_name, "Test Product")

    def test_get_line_values_code_only(self):
        wizard = self._create_wizard()
        row_values = {
            "Product Template": "",
            "Internal Reference": "TST001",
            "Vendor": "Test Supplier",
        }
        result = wizard._get_line_values(row_values=row_values)
        self.assertEqual(result["product_code"], "TST001")
        self.assertEqual(result["product_name"], "TST001")
        self.assertIn("Product Code added as Product Name", result["log_info"])
        self.assertEqual(result["state"], "error")

    def test_get_line_values_with_numeric_price(self):
        wizard = self._create_wizard()
        row_values = {
            "Product Template": "Test",
            "Internal Reference": "TST002",
            "Vendor": "Supplier",
            "Price": 99.99,
        }
        result = wizard._get_line_values(row_values=row_values)
        self.assertEqual(result["price"], 99.99)

    def test_get_line_values_min_qty_zero(self):
        wizard = self._create_wizard()
        row_values = {
            "Product Template": "Test",
            "Internal Reference": "TST003",
            "Vendor": "Supplier",
            "Quantity": "0",
        }
        result = wizard._get_line_values(row_values=row_values)
        self.assertEqual(result["min_qty"], 0)

    def test_get_line_values_with_barcode(self):
        wizard = self._create_wizard()
        row_values = {
            "Product Template": "Test",
            "Internal Reference": "TST004",
            "Vendor": "Supplier",
            "Barcode": 1234567890123,
        }
        result = wizard._get_line_values(row_values=row_values)
        self.assertEqual(result["product_barcode"], "1234567890123")

    def test_get_line_values_decimal_comma(self):
        wizard = self._create_wizard()
        row_values = {
            "Product Template": "Test",
            "Vendor": "Supplier",
            "Price": "12,50",
            "Quantity": "1.234,5",
            "Delivery Lead Time": "3,0",
        }
        result = wizard._get_line_values(row_values=row_values)
        self.assertEqual(result["price"], 12.5)
        self.assertEqual(result["min_qty"], 1234.5)
        self.assertEqual(result["delay"], 3)
        self.assertEqual(result["state"], "2validate")

    def test_get_line_values_thousands_separator(self):
        wizard = self._create_wizard()
        row_values = {
            "Product Template": "Test",
            "Vendor": "Supplier",
            "Price": "1,234.50",
        }
        result = wizard._get_line_values(row_values=row_values)
        self.assertEqual(result["price"], 1234.5)

    def test_get_line_values_invalid_number(self):
        wizard = self._create_wizard()
        row_values = {
            "Product Template": "Test",
            "Vendor": "Supplier",
            "Price": "abc",
            "Sequence": "1.5",
        }
        result = wizard._get_line_values(row_values=row_values)
        self.assertNotIn("price", result)
        self.assertNotIn("sequence", result)
        self.assertEqual(result["state"], "error")
        self.assertIn("abc", result["log_info"])
        self.assertIn("1.5", result["log_info"])

    def test_get_line_values_sequence(self):
        wizard = self._create_wizard()
        row_values = {
            "Product Template": "Test",
            "Vendor": "Supplier",
            "Sequence": "2.0",
        }
        result = wizard._get_line_values(row_values=row_values)
        self.assertEqual(result["sequence"], 2)
        del row_values["Sequence"]
        result = wizard._get_line_values(row_values=row_values)
        self.assertNotIn("sequence", result)
        self.assertNotIn("min_qty", result)

    def test_import_csv_no_sequence_uses_default(self):
        rows = [
            {
                "Vendor": "Test Supplier",
                "Product Template": "Test Product",
                "Price": "15.00",
            },
        ]
        wizard = self._create_wizard_with_csv(
            rows, fieldnames=["Vendor", "Product Template", "Price"]
        )
        wizard.action_import_file()
        default = self.env["product.supplierinfo"].default_get(["sequence"])
        self.assertEqual(wizard.import_line_ids.sequence, default.get("sequence"))

    def test_compute_supplierinfo_count(self):
        line1, wizard = self._create_line()
        self.env["product.supplierinfo.import.line"].create(
            {
                "import_id": wizard.id,
                "product_code": "TST002",
                "product_name": "Product 2",
                "supplier_name": "Supplier 2",
            }
        )
        wizard._compute_supplierinfo_count()
        self.assertEqual(wizard.supplierinfo_count, 0)
        line1.product_supplierinfo_id = self._create_supplierinfo()
        wizard._compute_supplierinfo_count()
        self.assertEqual(wizard.supplierinfo_count, 1)

    def test_button_open_import_line(self):
        wizard = self._create_wizard()
        action = wizard.button_open_import_line()
        self.assertIn("import_hide", action["context"])
        self.assertFalse(action["context"]["import_hide"])

    def test_button_open_supplierinfo(self):
        line, wizard = self._create_line()
        supplierinfo = self._create_supplierinfo()
        line.product_supplierinfo_id = supplierinfo
        action = wizard.button_open_supplierinfo()
        self.assertEqual(action["res_model"], "product.supplierinfo")
        self.assertIn(("id", "in", [supplierinfo.id]), action["domain"])

    def test_button_open_supplierinfo_no_supplierinfo(self):
        wizard = self._create_wizard()
        action = wizard.button_open_supplierinfo()
        self.assertEqual(action["res_model"], "product.supplierinfo")
        self.assertIn(("id", "in", []), action["domain"])

    def test_create_supplierinfo_with_extra_values(self):
        supplierinfo = self._create_supplierinfo({"price": 20.0, "min_qty": 5.0})
        self.assertTrue(supplierinfo.exists())
        self.assertEqual(supplierinfo.partner_id, self.supplier)
        self.assertEqual(supplierinfo.price, 20.0)
        self.assertEqual(supplierinfo.min_qty, 5.0)

    # === Import CSV flow ===

    def test_import_csv_file(self):
        rows = [
            {
                "Vendor": "Test Supplier",
                "Product Template": "Test Product",
                "Internal Reference": "TST001",
                "Vendor Product Name": "Vendor Product",
                "Vendor Product Code": "VCODE001",
                "Sequence": "10",
                "Currency": "USD",
                "Quantity": "1",
                "Start Date": "2024-01-01",
                "End Date": "2024-12-31",
                "Price": "15.00",
                "Delivery Lead Time": "7",
            },
        ]
        wizard = self._create_wizard_with_csv(rows)
        wizard.action_import_file()
        self.assertTrue(wizard.import_line_ids)
        self.assertEqual(len(wizard.import_line_ids), 1)
        line = wizard.import_line_ids[0]
        self.assertEqual(line.product_code, "TST001")
        self.assertEqual(line.product_name, "Test Product")
        self.assertEqual(line.supplier_name, "Test Supplier")
        self.assertEqual(line.currency_code, "USD")
        self.assertEqual(line.price, 15.0)
        self.assertEqual(line.min_qty, 1)
        self.assertEqual(line.delay, 7)
        self.assertEqual(line.state, "2validate")

    def test_get_line_values_invalid_date(self):
        wizard = self._create_wizard()
        row_values = {
            "Product Template": "Test Product",
            "Vendor": "Test Supplier",
            "Start Date": "31/12/2024",
            "End Date": "n/a",
        }
        result = wizard._get_line_values(row_values=row_values)
        self.assertFalse(result["date_start"])
        self.assertFalse(result["date_end"])
        self.assertEqual(result["state"], "error")
        self.assertIn("31/12/2024", result["log_info"])
        self.assertIn("n/a", result["log_info"])

    def test_get_line_values_short_csv_row(self):
        # csv.DictReader gives None for the cells missing from a short row
        wizard = self._create_wizard()
        row_values = {
            "Vendor": "Test Supplier",
            "Product Template": "Test Product",
            "Price": "15.00",
            "Vendor Product Name": None,
            "Vendor Product Code": None,
            "Start Date": None,
        }
        result = wizard._get_line_values(row_values=row_values)
        self.assertEqual(result["product_name"], "Test Product")
        self.assertEqual(result["price"], 15.0)
        self.assertEqual(result["supplier_product_name"], "")
        self.assertEqual(result["supplier_product_code"], "")
        self.assertFalse(result["date_start"])
        self.assertEqual(result["state"], "2validate")

    def test_full_import_validate_process(self):
        rows = [
            {
                "Vendor": "Test Supplier",
                "Product Template": "Test Product",
                "Internal Reference": "TST001",
                "Vendor Product Name": "Vendor Product",
                "Vendor Product Code": "VCODE001",
                "Sequence": "10",
                "Currency": "USD",
                "Quantity": "1",
                "Start Date": "2024-01-01",
                "End Date": "2024-12-31",
                "Price": "15.00",
                "Discount": "12,5",
                "Delivery Lead Time": "7",
            },
        ]
        wizard = self._create_wizard_with_csv(rows)
        wizard.action_import_file()
        self.assertEqual(wizard.import_line_ids.discount, 12.5)
        wizard.action_validate()
        line = wizard.import_line_ids[0]
        self.assertEqual(line.state, "pass")
        self.assertEqual(line.action, "create")
        self.assertEqual(line.supplier_id, self.supplier)
        self.assertEqual(line.product_tmpl_id, self.product_template)
        self.assertEqual(line.currency_id, self.currency_usd)
        wizard.action_process()
        self.assertEqual(line.state, "done")
        self.assertTrue(line.product_supplierinfo_id)
        supplierinfo = line.product_supplierinfo_id
        self.assertEqual(supplierinfo.partner_id, self.supplier)
        self.assertEqual(supplierinfo.product_tmpl_id, self.product_template)
        self.assertEqual(supplierinfo.min_qty, 1)
        self.assertEqual(supplierinfo.price, 15.0)
        self.assertEqual(supplierinfo.discount, 12.5)
        self.assertEqual(supplierinfo.currency_id, self.currency_usd)
        self.assertEqual(supplierinfo.delay, 7)

    def test_import_validate_error_no_supplier(self):
        rows = [
            {
                "Vendor": "Non Existent Supplier",
                "Product Template": "Test Product",
                "Internal Reference": "TST001",
                "Currency": "USD",
                "Price": "10.00",
            },
        ]
        wizard = self._create_wizard_with_csv(rows)
        wizard.action_import_file()
        wizard.action_validate()
        line = wizard.import_line_ids[0]
        self.assertEqual(line.state, "error")
        self.assertIn("No supplier found", line.log_info)

    def test_import_validate_error_no_product(self):
        rows = [
            {
                "Vendor": "Test Supplier",
                "Product Template": "Non Existent Product",
                "Internal Reference": "NONEXIST",
                "Currency": "USD",
                "Price": "10.00",
            },
        ]
        wizard = self._create_wizard_with_csv(rows)
        wizard.action_import_file()
        wizard.action_validate()
        line = wizard.import_line_ids[0]
        self.assertEqual(line.state, "error")
        self.assertIn("No product found", line.log_info)

    def test_import_validate_error_no_currency(self):
        rows = [
            {
                "Vendor": "Test Supplier",
                "Product Template": "Test Product",
                "Internal Reference": "TST001",
                "Currency": "__NONEXISTENT__",
                "Price": "10.00",
            },
        ]
        wizard = self._create_wizard_with_csv(rows)
        wizard.action_import_file()
        wizard.action_validate()
        line = wizard.import_line_ids[0]
        self.assertEqual(line.state, "error")
        self.assertIn("No currency found", line.log_info)

    def test_import_multiple_lines(self):
        rows = [
            {
                "Vendor": "Test Supplier",
                "Product Template": "Test Product",
                "Internal Reference": "TST001",
                "Currency": "USD",
                "Price": "10.00",
            },
            {
                "Vendor": "Test Supplier",
                "Product Template": "Test Product",
                "Internal Reference": "TST001",
                "Currency": "USD",
                "Price": "20.00",
            },
        ]
        wizard = self._create_wizard_with_csv(rows)
        wizard.action_import_file()
        self.assertEqual(len(wizard.import_line_ids), 2)
        wizard.action_validate()
        for line in wizard.import_line_ids:
            self.assertEqual(line.state, "pass")
        wizard.action_process()
        for line in wizard.import_line_ids:
            self.assertEqual(line.state, "done")
            self.assertTrue(line.product_supplierinfo_id)

    # === Line-level tests ===

    def test_onchange_product_tmpl_id(self):
        line, _wizard = self._create_line(
            {"product_name": False, "product_code": False}
        )
        self.assertFalse(line.product_name)
        self.assertFalse(line.product_code)
        line.product_tmpl_id = self.product_template
        line.onchange_product_tmpl_id()
        self.assertEqual(line.product_name, "Test Product")
        self.assertEqual(line.product_code, "TST001")

    def test_onchange_product_tmpl_id_keeps_imported_values(self):
        template, _red, _blue = self._create_template_with_variants()
        line, _wizard = self._create_line(
            {
                "product_code": "IMPORTED",
                "product_name": "Imported Name",
                "product_barcode": "IMPORTEDBARCODE",
            }
        )
        # A multi-variant template has no internal reference or barcode
        line.product_tmpl_id = template
        line.onchange_product_tmpl_id()
        self.assertEqual(line.product_name, "Shirt")
        self.assertEqual(line.product_code, "IMPORTED")
        self.assertEqual(line.product_barcode, "IMPORTEDBARCODE")
        line.product_tmpl_id = False
        line.onchange_product_tmpl_id()
        self.assertEqual(line.product_name, "Shirt")
        self.assertEqual(line.product_code, "IMPORTED")
        self.assertEqual(line.product_barcode, "IMPORTEDBARCODE")

    def test_onchange_product_tmpl_id_clears_other_variant(self):
        _template, red, _blue = self._create_template_with_variants()
        line, _wizard = self._create_line({"product_id": red.id})
        line.product_tmpl_id = self.product_template
        line.onchange_product_tmpl_id()
        self.assertFalse(line.product_id)
        self.assertEqual(line.product_code, "TST001")

    def test_onchange_product_id(self):
        template, red, _blue = self._create_template_with_variants()
        line, _wizard = self._create_line({"product_barcode": False})
        line.product_id = red
        line.onchange_product_id()
        self.assertEqual(line.product_tmpl_id, template)
        self.assertEqual(line.product_code, "SHIRT-R")
        self.assertEqual(line.product_barcode, "SHIRTRED")
        line.product_id = False
        line.onchange_product_id()
        self.assertEqual(line.product_tmpl_id, template)
        self.assertEqual(line.product_name, "Shirt")
        self.assertEqual(line.product_code, "SHIRT-R")
        self.assertEqual(line.product_barcode, "SHIRTRED")

    def test_onchange_supplier_id(self):
        line, _wizard = self._create_line()
        line.supplier_id = self.supplier
        line.onchange_supplier_id()
        self.assertEqual(line.supplier_name, "Test Supplier")

    def test_check_supplier_already_set(self):
        line, _wizard = self._create_line({"supplier_id": self.supplier.id})
        supplier, log_info = line._check_supplier()
        self.assertEqual(supplier, self.supplier)
        self.assertFalse(log_info)

    def test_check_supplier_found(self):
        line, _wizard = self._create_line()
        supplier, log_info = line._check_supplier()
        self.assertEqual(supplier, self.supplier)
        self.assertFalse(log_info)

    def test_check_supplier_not_found(self):
        line, _wizard = self._create_line({"supplier_name": "Non Existent Supplier"})
        supplier, log_info = line._check_supplier()
        self.assertFalse(supplier)
        self.assertIn("No supplier found", log_info)

    def test_check_supplier_multiple(self):
        partners = self.env["res.partner"].search([("parent_id", "=", False)], limit=2)
        values = {"name": "Test Supplier"}
        if "supplier_rank" in partners._fields:
            values["supplier_rank"] = 0
        partners.write(values)
        line, _wizard = self._create_line()
        supplier, log_info = line._check_supplier()
        self.assertFalse(supplier)
        self.assertIn("More than one supplier", log_info)

    def test_check_supplier_whitespace_and_case(self):
        line, _wizard = self._create_line({"supplier_name": "  test supplier  "})
        supplier, log_info = line._check_supplier()
        self.assertEqual(supplier, self.supplier)
        self.assertFalse(log_info)

    def test_check_supplier_empty_name(self):
        line, _wizard = self._create_line({"supplier_name": "   "})
        supplier, log_info = line._check_supplier()
        self.assertFalse(supplier)
        self.assertIn("No supplier name provided", log_info)

    def test_check_supplier_rank_disambiguation(self):
        partner_obj = self.env["res.partner"]
        if "supplier_rank" not in partner_obj._fields:
            self.skipTest("res.partner.supplier_rank requires the account module")
        vendor = partner_obj.create(
            {
                "name": "Ranked Supplier",
                "supplier_rank": 1,
                "parent_id": False,
                "company_id": self.env.company.id,
            }
        )
        partner_obj.create(
            {
                "name": "Ranked Supplier",
                "supplier_rank": 0,
                "parent_id": False,
                "company_id": self.env.company.id,
            }
        )
        line, _wizard = self._create_line({"supplier_name": "Ranked Supplier"})
        supplier, log_info = line._check_supplier()
        self.assertEqual(supplier, vendor)
        self.assertFalse(log_info)

    def test_check_product_already_set(self):
        line, _wizard = self._create_line({"product_tmpl_id": self.product_template.id})
        product, log_info = line._check_product()
        self.assertEqual(product, self.product_template)
        self.assertFalse(log_info)

    def test_check_product_found_by_code(self):
        line, _wizard = self._create_line()
        product, log_info = line._check_product()
        self.assertEqual(product, self.product_template)
        self.assertFalse(log_info)

    def test_check_product_found_by_barcode(self):
        self.product_template.barcode = "BARCODE001"
        line, _wizard = self._create_line(
            {
                "product_code": False,
                "product_barcode": "BARCODE001",
            }
        )
        product, log_info = line._check_product()
        self.assertEqual(product, self.product_template)
        self.assertFalse(log_info)

    def _create_template_with_variants(self):
        attribute = self.env["product.attribute"].create(
            {
                "name": "Color",
                "value_ids": [(0, 0, {"name": "Red"}), (0, 0, {"name": "Blue"})],
            }
        )
        template = self.env["product.template"].create(
            {
                "name": "Shirt",
                "attribute_line_ids": [
                    (
                        0,
                        0,
                        {
                            "attribute_id": attribute.id,
                            "value_ids": [(6, 0, attribute.value_ids.ids)],
                        },
                    )
                ],
            }
        )
        red, blue = template.product_variant_ids
        red.write({"barcode": "SHIRTRED", "default_code": "SHIRT-R"})
        blue.write({"barcode": "SHIRTBLUE", "default_code": "SHIRT-B"})
        return template, red, blue

    def test_action_validate_variant_by_barcode(self):
        template, _red, blue = self._create_template_with_variants()
        line, _wizard = self._create_line(
            {
                "supplier_id": self.supplier.id,
                "product_code": False,
                "product_name": "Shirt",
                "product_barcode": "SHIRTBLUE",
            }
        )
        result = line._action_validate()
        self.assertEqual(result["state"], "pass")
        self.assertEqual(result["product_tmpl_id"], template.id)
        self.assertEqual(result["product_id"], blue.id)
        self.assertEqual(result["product_code"], "SHIRT-B")

    def test_action_validate_variant_by_code(self):
        template, red, _blue = self._create_template_with_variants()
        line, _wizard = self._create_line(
            {
                "supplier_id": self.supplier.id,
                "product_code": "SHIRT-R",
                "product_name": "Shirt",
            }
        )
        result = line._action_validate()
        self.assertEqual(result["product_tmpl_id"], template.id)
        self.assertEqual(result["product_id"], red.id)

    def test_action_validate_single_variant(self):
        line, _wizard = self._create_line({"supplier_id": self.supplier.id})
        result = line._action_validate()
        self.assertEqual(result["product_tmpl_id"], self.product_template.id)
        self.assertEqual(
            result["product_id"], self.product_template.product_variant_id.id
        )

    def test_action_validate_template_set_single_variant(self):
        line, _wizard = self._create_line(
            {
                "supplier_id": self.supplier.id,
                "product_tmpl_id": self.product_template.id,
                "product_code": False,
                "product_name": False,
            }
        )
        result = line._action_validate()
        self.assertEqual(
            result["product_id"], self.product_template.product_variant_id.id
        )

    def test_action_validate_template_by_name_has_no_variant(self):
        template, _red, _blue = self._create_template_with_variants()
        line, _wizard = self._create_line(
            {
                "supplier_id": self.supplier.id,
                "product_code": False,
                "product_name": "Shirt",
            }
        )
        result = line._action_validate()
        self.assertEqual(result["product_tmpl_id"], template.id)
        self.assertFalse(result["product_id"])

    def test_check_product_found_by_name(self):
        line, _wizard = self._create_line(
            {
                "product_code": False,
                "product_name": "Test Product",
            }
        )
        product, log_info = line._check_product()
        self.assertEqual(product, self.product_template)
        self.assertFalse(log_info)

    def test_check_product_found_by_display_name(self):
        line, _wizard = self._create_line(
            {
                "product_code": False,
                "product_name": "[TST001] Test Product",
            }
        )
        product, log_info = line._check_product()
        self.assertEqual(product, self.product_template)
        self.assertFalse(log_info)

    def test_check_product_not_found(self):
        line, _wizard = self._create_line(
            {
                "product_code": "NONEXIST",
                "product_name": "No Product Here",
            }
        )
        product, log_info = line._check_product()
        self.assertFalse(product)
        self.assertIn("No product found", log_info)

    def test_check_product_multiple(self):
        self.env["product.template"].create(
            {
                "name": "Test Product",
                "default_code": "TST001",
                "company_id": self.env.company.id,
            }
        )
        line, _wizard = self._create_line()
        product, log_info = line._check_product()
        self.assertFalse(product)
        self.assertIn("More than one product", log_info)

    def test_check_currency_already_set(self):
        line, _wizard = self._create_line({"currency_id": self.currency_usd.id})
        currency, log_info = line._check_currency()
        self.assertEqual(currency, self.currency_usd)
        self.assertFalse(log_info)

    def test_check_currency_found(self):
        line, _wizard = self._create_line()
        currency, log_info = line._check_currency()
        self.assertEqual(currency, self.currency_usd)
        self.assertFalse(log_info)

    def test_check_currency_not_found(self):
        line, _wizard = self._create_line({"currency_code": "__NONEXISTENT__"})
        currency, log_info = line._check_currency()
        self.assertFalse(currency)
        self.assertIn("No currency found", log_info)

    def test_check_currency_inactive(self):
        inactive_currency = self.env["res.currency"].create(
            {
                "name": "TST",
                "symbol": "T",
                "currency_unit_label": "Test",
                "currency_subunit_label": "Test sub",
                "active": False,
            }
        )
        line, _wizard = self._create_line({"currency_code": "TST"})
        currency, log_info = line._check_currency()
        self.assertEqual(currency, inactive_currency)
        self.assertIn("'TST' is inactive.", log_info)

    def test_action_validate_success(self):
        line, _wizard = self._create_line(
            {
                "supplier_id": self.supplier.id,
                "product_tmpl_id": self.product_template.id,
                "currency_id": self.currency_usd.id,
            }
        )
        result = line._action_validate()
        self.assertEqual(result["state"], "pass")
        self.assertEqual(result["action"], "create")
        self.assertEqual(result["supplier_id"], self.supplier.id)
        self.assertEqual(result["product_tmpl_id"], self.product_template.id)
        self.assertEqual(result["currency_id"], self.currency_usd.id)

    def test_action_validate_failure(self):
        line, _wizard = self._create_line(
            {
                "supplier_name": "Non Existent",
                "product_code": "NONEXIST",
                "product_name": "Non Existent Product Name",
                "currency_code": "__NONEXISTENT__",
            }
        )
        result = line._action_validate()
        self.assertEqual(result["state"], "error")
        self.assertEqual(result["action"], "nothing")
        self.assertIn("No supplier found", result["log_info"])
        self.assertIn("No product found", result["log_info"])
        self.assertIn("No currency found", result["log_info"])

    def test_action_process(self):
        line, _wizard = self._create_line(
            {
                "supplier_id": self.supplier.id,
                "product_tmpl_id": self.product_template.id,
                "currency_id": self.currency_usd.id,
                "price": 15.0,
                "min_qty": 2.0,
                "delay": 3,
                "sequence": 5,
                "action": "create",
            }
        )
        result = line._action_process()
        self.assertEqual(result["state"], "done")
        self.assertEqual(result["log_info"], "")
        self.assertTrue(result["product_supplierinfo_id"])
        supplierinfo = self.env["product.supplierinfo"].browse(
            result["product_supplierinfo_id"]
        )
        self.assertTrue(supplierinfo.exists())
        self.assertEqual(supplierinfo.partner_id, self.supplier)
        self.assertEqual(supplierinfo.product_tmpl_id, self.product_template)
        self.assertEqual(supplierinfo.currency_id, self.currency_usd)
        self.assertEqual(supplierinfo.price, 15.0)
        self.assertEqual(supplierinfo.min_qty, 2.0)
        self.assertEqual(supplierinfo.delay, 3)
        self.assertEqual(supplierinfo.sequence, 5)

    def test_action_process_nothing(self):
        line, _wizard = self._create_line(
            {
                "supplier_id": self.supplier.id,
                "product_tmpl_id": self.product_template.id,
                "currency_id": self.currency_usd.id,
                "state": "pass",
                "action": "nothing",
            }
        )
        supplierinfo_count = self.env["product.supplierinfo"].search_count([])
        result = line._action_process()
        self.assertEqual(result["state"], "done")
        self.assertNotIn("product_supplierinfo_id", result)
        self.assertEqual(
            self.env["product.supplierinfo"].search_count([]), supplierinfo_count
        )

    def test_action_validate_keeps_imported_codes(self):
        line, _wizard = self._create_line(
            {
                "supplier_id": self.supplier.id,
                "product_code": "NONEXIST",
                "product_barcode": "0000000000000",
                "product_name": "Non Existent Product Name",
            }
        )
        result = line._action_validate()
        self.assertEqual(result["state"], "error")
        self.assertEqual(result["product_code"], "NONEXIST")
        self.assertEqual(result["product_barcode"], "0000000000000")

    def test_get_line_values_no_currency_column(self):
        wizard = self._create_wizard()
        row_values = {
            "Product Template": "Test Product",
            "Vendor": "Test Supplier",
            "Price": "10",
        }
        result = wizard._get_line_values(row_values=row_values)
        self.assertEqual(result["currency_code"], wizard.company_id.currency_id.name)

    def test_product_supplierinfo_values(self):
        line, _wizard = self._create_line(
            {
                "supplier_id": self.supplier.id,
                "product_tmpl_id": self.product_template.id,
                "currency_id": self.currency_usd.id,
                "price": 25.0,
                "min_qty": 3.0,
                "delay": 10,
                "sequence": 2,
                "date_start": "2024-06-01",
                "date_end": "2024-12-31",
            }
        )
        values = line._product_supplierinfo_values()
        self.assertEqual(values["partner_id"], self.supplier.id)
        self.assertEqual(values["product_tmpl_id"], self.product_template.id)
        self.assertEqual(values["min_qty"], 3.0)
        self.assertEqual(values["price"], 25.0)
        self.assertEqual(values["currency_id"], self.currency_usd.id)
        self.assertEqual(values["delay"], 10)
        self.assertEqual(values["sequence"], 2)
        self.assertEqual(values["date_start"], fields.Date.to_date("2024-06-01"))
        self.assertEqual(values["date_end"], fields.Date.to_date("2024-12-31"))

    def test_state_computation(self):
        wizard = self._create_wizard()
        self.assertEqual(wizard.state, "draft")
        line, _wizard = self._create_line({"import_id": wizard.id})
        wizard._compute_state()
        self.assertEqual(wizard.state, "2validate")
        line.write({"state": "pass"})
        wizard._compute_state()
        self.assertEqual(wizard.state, "pass")
        line.write({"state": "done"})
        wizard._compute_state()
        self.assertEqual(wizard.state, "done")
        line2 = self.env["product.supplierinfo.import.line"].create(
            {
                "import_id": wizard.id,
                "product_code": "TST002",
                "product_name": "Product 2",
            }
        )
        line2.write({"state": "error"})
        wizard._compute_state()
        self.assertEqual(wizard.state, "error")
