==================
Base Import Wizard
==================

.. |badge1| image:: https://img.shields.io/badge/licence-AGPL--3-blue.png
    :target: http://www.gnu.org/licenses/agpl-3.0-standalone.html
    :alt: License: AGPL-3

|badge1|

Base abstract module for implementing different import wizards.

This module does not import anything by itself. It provides two abstract
models, ``base.import`` and ``base.import.line``, with all the common logic
needed to read a CSV, XLS or XLSX file, store each row as a line, validate the
lines and finally process them. Each specific import wizard (contacts,
products, pickings, inventories...) inherits from these models and only has to
define which columns it reads and what to do with every line.

**Table of contents**

.. contents::
   :local:

Features
========

* Read **CSV**, **XLS** and **XLSX** files. The file type is detected from its
  content (mimetype) and, if that fails, from the file extension.
* CSV delimiter and quote character are detected automatically. Files saved by
  Excel as "CSV UTF-8" (with BOM) are supported.
* XLS/XLSX files with **several sheets** are supported: every non-empty sheet
  is read, using its first row as header.
* **Header validation**: each wizard can define the columns that are required,
  so a file with a wrong header is rejected before creating any line.
* Two-step workflow: lines are first **validated** (looking for the related
  records, checking values...) and then **processed** (creating or updating
  records). Errors are stored per line, so they can be fixed and validated
  again.
* Validation and processing are done in **chunks** (``split_size``, 100 lines
  by default) committing after each chunk, so big files can be handled without
  losing the work already done.
* Helpers to read cell values: dates (Excel serial dates or text), numbers
  (with decimal comma and thousands separators), booleans and codes.
* The import wizard has chatter (``mail.thread`` and ``mail.activity.mixin``).
* A common **Settings > Import Data** menu where the specific wizards can add
  their own menu entries.

Usage
=====

The usage is the same in every wizard that depends on this module:

#. Go to the wizard menu (usually under *Settings > Import Data*) and create a
   new import.
#. Upload the file. The *Help* tab of each wizard usually lists the column
   names that must be used in the header of the file.
#. Click **Import**. The file is read and one line is created for every row.
   If the header does not contain the required columns, an error is shown
   with the list of missing columns and no line is created.
   Clicking *Import* again deletes the existing lines and reads the file again.
#. Click **Validate**. Every line is checked and gets one of these states:

   * *Validated*: the line is correct and ready to be processed.
   * *Error*: something is wrong; the reason is shown in the *Log Info* of
     the line and in the *Error Log* tab of the wizard.

   Lines can be edited (from the *Import Lines* smart button) and validated
   again.
#. Click **Process**. Validated lines are processed according to their
   *Action* and moved to *Processed* state.

Wizard states
~~~~~~~~~~~~~

The state of the wizard is computed from the state of its lines:

============== ===============================================================
State          Meaning
============== ===============================================================
Draft          No lines yet (file not imported).
To validate    There are lines pending to validate.
Error          At least one line is in error.
Validated      All lines are validated or processed.
Processed      All lines are processed.
============== ===============================================================

Supported files
~~~~~~~~~~~~~~~

* **CSV**: encoded in UTF-8, with or without BOM. The first row must be the
  header.
* **XLS**: read with ``xlrd``. **XLSX**: read with ``openpyxl``. The first row
  of each sheet must be the header. Empty sheets are skipped. Formulas are
  read as their last calculated value.

XLSX values are converted to the same format ``xlrd`` returns for XLS files,
so every wizard receives the same values whatever the file type:

* empty cells are ``""`` (not ``None``),
* numbers are ``float`` (``5`` is read as ``5.0``),
* dates and times are Excel serial numbers in the 1900 date system, so they
  can be converted with ``convert2date(value)`` or
  ``xlrd.xldate.xldate_as_datetime(value, 0)``. Workbooks using the 1904 date
  system are converted too.

Development
===========

To create a new import wizard, create a module that depends on
``base_import_wizard`` and inherit both abstract models.

Wizard model
~~~~~~~~~~~~

.. code-block:: python

    from odoo import fields, models

    from odoo.addons.base_import_wizard.models.base_import import convert2str


    class ProductImport(models.Model):
        _name = "product.import"
        _inherit = "base.import"
        _description = "Wizard to import products"

        import_line_ids = fields.One2many(
            comodel_name="product.import.line",
        )

        def _get_required_columns(self):
            columns = super()._get_required_columns()
            columns += ["Name", ("Code", "Reference")]
            return columns

        def _get_line_values(self, row_values, datemode=False):
            self.ensure_one()
            values = super()._get_line_values(row_values, datemode=datemode)
            if row_values:
                log_infos = []
                values.update(
                    {
                        "product_name": self._get_row_value(row_values, "Name"),
                        "product_code": convert2str(
                            self._get_row_value(row_values, "Code", "Reference", "")
                        ),
                        "product_price": self._convert_row_number(
                            self._get_row_value(row_values, "Price"),
                            "Price",
                            log_infos,
                        ),
                        "log_info": "\n".join(log_infos),
                    }
                )
            return values

Line model
~~~~~~~~~~

.. code-block:: python

    class ProductImportLine(models.Model):
        _name = "product.import.line"
        _inherit = "base.import.line"
        _description = "Product import lines"

        import_id = fields.Many2one(
            comodel_name="product.import",
        )
        action = fields.Selection(
            selection_add=[("create", "Create")],
            ondelete={"create": "set default"},
        )
        product_name = fields.Char()
        product_code = fields.Char()
        product_price = fields.Float()

        def _action_validate(self):
            update_values = super()._action_validate()
            log_info = "" if self.product_name else "Name is required."
            state = "error" if log_info else "pass"
            update_values.update(
                {
                    "log_info": log_info,
                    "state": state,
                    "action": "create" if state == "pass" else "nothing",
                }
            )
            return update_values

        def _action_process(self):
            update_values = super()._action_process()
            if self.action == "create":
                self.env["product.product"].create({...})
                update_values["state"] = "done"
            return update_values

Finally, add the access rules, the views (list and form for the wizard and
the lines, with the *Import*, *Validate* and *Process* buttons) and a menu,
usually under ``base_import_wizard.base_import_menu``.

Methods to override
~~~~~~~~~~~~~~~~~~~

``base.import``:

* ``_get_line_values(row_values, datemode=False)``: receives a row as a
  dictionary ``{column name: value}`` and returns the values to create the
  line, or a falsy value to skip the row. ``datemode`` is the date mode of the
  Excel workbook, needed to convert Excel dates.
* ``_get_required_columns()``: returns the list of columns that must be in the
  header of the file. Each element can be a column name (``"Name"``) or a
  tuple of alternative names for the same column (``("Code", "Reference")``),
  in which case it is enough that one of them is present. By default it
  returns an empty list, so the header is not checked.

``base.import.line``:

* ``_action_validate()``: returns the values to write in the line after
  validating it. It must set at least ``state`` (``pass`` or ``error``) and
  usually ``log_info`` and ``action``.
* ``_action_process()``: returns the values to write in the line after
  processing it. The base implementation sets the line as ``done`` when the
  action is ``nothing``.

Header validation
~~~~~~~~~~~~~~~~~

``_check_header(header, required_columns=None, sheet_name=False)`` is called
automatically when reading the file (once for CSV files and once per sheet for
XLS/XLSX files), using the columns returned by ``_get_required_columns``.
It can also be called directly with a specific list of columns:

.. code-block:: python

    self._check_header(header, required_columns=["Name", ("Code", "Reference")])

If any column is missing it raises a ``ValidationError`` like::

    Sheet 'Sheet1': The file header is incorrect.
    Missing columns: Name, Code / Reference

Column names are compared exactly (case and spaces included), the same way
the row values are read.

Helpers
~~~~~~~

Methods of ``base.import``:

* ``_get_row_value(row_values, column_name, source_name=None, default=False)``:
  returns the value of ``column_name`` or, if that column does not exist, the
  value of ``source_name``. Useful to accept alternative column names.
* ``_convert_row_date(value, column_name, log_infos, datemode=False)``:
  converts an Excel date or a text date into a ``date``. If the value cannot
  be read, a message is added to ``log_infos``.
* ``_convert_row_number(value, column_name, log_infos, integer=False)``:
  converts a cell into a number, accepting ``12,50``, ``1.234,50`` or
  ``1,234.50``. Returns ``None`` for empty cells, so the field default is
  used, and adds a message to ``log_infos`` if the value cannot be read.

Functions in ``odoo.addons.base_import_wizard.models.base_import``:

* ``convert2str(value)``: converts a cell into a stripped string. Numbers lose
  their decimal part (``123.0`` becomes ``"123"``), which is useful for codes
  read from Excel. Do not use it for decimal values.
* ``convert2bool(value, default=False)``: ``0``, ``false``, ``f``, ``no`` and
  ``n`` are considered ``False``; empty values return ``default``.
* ``convert2date(value, datemode=0, timezone_name="UTC")``: converts an Excel
  date, a text, a ``date`` or a ``datetime`` into a ``datetime`` in UTC.
  Returns ``False`` if the value cannot be read.
* ``convert2xlrd(value)``: converts a value read with ``openpyxl`` into the
  value ``xlrd`` would return (used internally to read XLSX files).
* ``check_number(value)``: returns the value as ``int`` or ``float``, or
  ``False`` if it is not a number.

Known issues / Roadmap
======================

* Only UTF-8 CSV files are supported. Files with other encodings (e.g.
  Latin-1) are reported as an unsupported file format.
* Rows where all the cells are empty are passed to ``_get_line_values``; each
  wizard must skip them by returning a falsy value.

Bug Tracker
===========

Bugs are tracked on `GitHub Issues <https://github.com/avanzosc/odoo-addons/issues>`_.
In case of trouble, please check there if your issue has already been reported.
If you spotted it first, help us to smash it by providing a detailed and welcomed
feedback.

Do not contact contributors directly about support or help with technical issues.

Credits
=======

Authors
~~~~~~~

* AvanzOSC

Contributors
~~~~~~~~~~~~

* Oihane Crucelaegui <oihanecrucelaegi@avanzosc.es>
