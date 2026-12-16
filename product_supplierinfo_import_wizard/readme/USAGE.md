To use this module, you need to be in the *Settings / Technical* group
(since access is restricted to `base.group_system`).

1. Go to *Settings > Import Data > Supplier Pricelists > Import Supplier
   Pricelists*.

2. Click **New** and fill in the following:
   - **File**: Upload a CSV, XLS or XLSX file with the supplier pricelist
     data.
   - **Company**: Select the company for which the pricelist applies
     (defaults to your current company).

3. The first row of the file holds the column names. Each column is matched
   first by its name in your user language and then by its English name, so
   both names below are accepted. The file must have at least the
   `Product Template` or the `Internal Reference` column; the other columns
   are optional.

   | English              | Spanish                             | Content                                   |
   | -------------------- | ----------------------------------- | ----------------------------------------- |
   | `Vendor`             | `Proveedor`                         | supplier name                             |
   | `Product Template`   | `Plantilla de producto`             | product name                              |
   | `Internal Reference` | `Referencia interna`                | product internal reference                |
   | `Barcode`            | `Código de barras`                  | product barcode                           |
   | `Vendor Product Name`| `Nombre del producto del proveedor` | vendor product name                       |
   | `Vendor Product Code`| `Código de producto del proveedor`  | vendor product code                       |
   | `Sequence`           | `Secuencia`                         | sequence (priority), a whole number       |
   | `Currency`           | `Moneda`                            | currency ISO code (e.g., EUR, USD)        |
   | `Quantity`           | `Cantidad`                          | minimum quantity                          |
   | `Price`              | `Precio`                            | purchase price                            |
   | `Discount`           | `Descuento`                         | discount (%)                              |
   | `Start Date`         | `Fecha de inicio`                   | start date                                |
   | `End Date`           | `Fecha de finalización`             | end date                                  |
   | `Delivery Lead Time` | `Plazo de entrega`                  | delivery lead time (days), a whole number |

   Numbers accept a decimal comma (`12,50`) as well as a decimal point.
   When `Currency` is empty, the company currency is used. The product is
   found by barcode, then by internal reference, then by name; when the
   barcode or reference points to a single variant, the price only applies
   to that variant.

4. Click **Import** to read the file and create the import lines.

5. Click **Validate** to check that suppliers, products, and currencies
   exist in the database. Lines with errors will be highlighted in red
   with a description of the problem.

6. If needed, edit lines directly in the editable list view to fix any
   validation errors (e.g., select the correct supplier or product manually),
   and validate again.

7. Click **Process** to create the `product.supplierinfo` records for all
   valid lines whose action is *Create*.

8. Use the **Supplierinfo Count** stat button to review the newly created
   supplier pricelist records.
