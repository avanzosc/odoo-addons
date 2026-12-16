# Copyright 2022 Oihane Crucelaegui - AvanzOSC
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl.html).

import base64
import datetime
import logging
import os
import threading
from io import BytesIO, StringIO

import pytz

from odoo import _, api, fields, models
from odoo.exceptions import UserError, ValidationError
from odoo.tools.mimetypes import guess_mimetype
from odoo.tools.misc import split_every

_logger = logging.getLogger(__name__)

try:
    import csv
except ImportError:
    csv = None

try:
    import xlrd
except ImportError:
    xlrd = None

try:
    import openpyxl
    from openpyxl.utils.datetime import to_excel
except ImportError:
    openpyxl = to_excel = None

IMPORT_STATUS = [
    ("draft", "Draft"),
    ("2validate", "To validate"),
    ("pass", "Validated"),
    ("error", "Error"),
    ("done", "Processed"),
]

FILE_TYPE_DICT = {
    "text/csv": ("csv", True, None),
    "application/vnd.ms-excel": ("xls", xlrd, "xlrd"),
    "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet": (
        "xlsx",
        openpyxl,
        "openpyxl",
    ),
}
EXTENSIONS = {
    "." + ext: handler for mime, (ext, handler, req) in FILE_TYPE_DICT.items()
}


def check_number(number):
    try:
        if isinstance(number, float) or isinstance(number, int):
            return number
        if "." in number:
            val = float(number)
        else:
            val = int(number)
        return val
    except ValueError:
        return False


def convert2str(value):
    if isinstance(value, float) or isinstance(value, int):
        new_value = str(value).strip()
        if "." in new_value:
            new_value = new_value[: new_value.index(".")]
        return new_value.strip(" \n\t")
    elif isinstance(value, tuple):
        return value[0].strip(" \n\t")
    else:
        return value.strip(" \n\t")


def convert2bool(value, default=False):
    if value in (None, ""):
        return default
    if isinstance(value, str):
        return value.strip().lower() not in ("0", "false", "f", "no", "n")
    return bool(value)


def convert2xlrd(value):
    """Convert a cell value read with openpyxl into the value xlrd would
    return, so wizards work the same with XLS and XLSX files:
      - empty cells: "" instead of None
      - numbers: float
      - dates and times: Excel serial number (always 1900 date system, so
        datemode is 0)
    """
    if value is None:
        return ""
    if isinstance(value, bool):
        return value
    if isinstance(value, int | float):
        return float(value)
    if isinstance(
        value,
        datetime.datetime | datetime.date | datetime.time | datetime.timedelta,
    ):
        return float(to_excel(value))
    return value


def convert2date(value, datemode=0, timezone_name="UTC"):
    if isinstance(value, datetime.datetime):
        date_value = value
    elif isinstance(value, datetime.date):
        date_value = datetime.datetime.combine(value, datetime.time())
    else:
        try:
            date_value = xlrd.xldate.xldate_as_datetime(value, datemode)
        except (TypeError, AttributeError):
            # not an Excel number (or xlrd not installed): try as text
            try:
                date_value = fields.Datetime.to_datetime(value)
            except (TypeError, ValueError):
                date_value = False
    if date_value and timezone_name:
        timezone = pytz.timezone(timezone_name)
        date_value = timezone.localize(date_value).astimezone(pytz.UTC)
        date_value = date_value.replace(tzinfo=None)
    return date_value


class BaseImport(models.AbstractModel):
    _name = "base.import"
    _description = "Abstract Model for Import Wizards"
    _order = "file_date desc"
    _inherit = ["mail.thread", "mail.activity.mixin"]

    name = fields.Char(
        compute="_compute_name",
        copy=False,
    )
    data = fields.Binary(
        string="File",
        copy=False,
    )
    filename = fields.Char(
        copy=False,
    )
    file_date = fields.Date(
        string="Import Date",
        required=True,
        default=fields.Date.context_today,
        copy=False,
    )
    import_line_ids = fields.One2many(
        comodel_name="base.import.line",
        inverse_name="import_id",
        string="Lines to Import",
        copy=False,
    )
    state = fields.Selection(
        selection=IMPORT_STATUS,
        compute="_compute_state",
        string="Status",
        store=True,
    )
    log_info = fields.Text(
        compute="_compute_log_info",
    )
    split_size = fields.Integer(default=100)

    @api.depends("filename", "file_date")
    def _compute_name(self):
        for file_import in self:
            file_import.name = f"{file_import.filename} - {file_import.file_date}"

    @api.depends(
        "import_line_ids",
        "import_line_ids.state",
    )
    def _compute_state(self):
        for bom_import in self:
            lines = bom_import.import_line_ids
            line_states = lines.mapped("state")
            if line_states and any([state == "error" for state in line_states]):
                bom_import.state = "error"
            elif line_states and all([state == "done" for state in line_states]):
                bom_import.state = "done"
            elif line_states and all(
                [state in ("pass", "done") for state in line_states]
            ):
                bom_import.state = "pass"
            elif lines:
                bom_import.state = "2validate"
            else:
                bom_import.state = "draft"

    @api.depends(
        "import_line_ids",
        "import_line_ids.log_info",
    )
    def _compute_log_info(self):
        for bom_import in self:
            lines = bom_import.import_line_ids
            logged_lines = lines.filtered("log_info")
            if logged_lines:
                bom_import.log_info = "\n".join(logged_lines.mapped("log_info"))
            else:
                bom_import.log_info = ""

    def _get_line_values(self, row_values, datemode=False):
        self.ensure_one()
        if row_values:
            return {
                "import_id": self.id,
            }
        return False

    def _get_row_value(self, row_values, column_name, source_name=None, default=False):
        self.ensure_one()
        if source_name is None:
            source_name = column_name
        return row_values.get(column_name, row_values.get(source_name, default))

    def _get_required_columns(self):
        """Hook to define the columns that must be present in the file header.

        Each element can be:
          - a string with the column name, e.g. ``"Name"``
          - a tuple/list with alternative names for the same column, so it is
            enough that one of them is present, e.g. ``("Product", "Code")``.
            This matches the ``column_name``/``source_name`` pair used in
            ``_get_row_value``.

        :return: list of required columns
        """
        self.ensure_one()
        return []

    def _check_header(self, header, required_columns=None, sheet_name=False):
        """Check that the file header contains every required column. Even if
        the file can be read, raise an error when the header is not correct.

        :param header: iterable with the column names read from the file
        :param required_columns: list of required columns, with the same
            format as ``_get_required_columns``. If not given,
            ``_get_required_columns`` is used.
        :param sheet_name: name of the sheet being read, shown in the error
        :raise ValidationError: if any required column is missing
        """
        self.ensure_one()
        if required_columns is None:
            required_columns = self._get_required_columns()
        if not required_columns:
            return True
        header_columns = {
            column for column in (header or []) if column not in (None, "")
        }
        missing_columns = []
        for required_column in required_columns:
            if isinstance(required_column, str):
                required_column = (required_column,)
            if not any(column in header_columns for column in required_column):
                missing_columns.append(" / ".join(required_column))
        if missing_columns:
            message = _(
                "The file header is incorrect.\nMissing columns: %(columns)s"
            ) % {"columns": ", ".join(missing_columns)}
            if sheet_name:
                message = _("Sheet '%(sheet)s': %(message)s") % {
                    "sheet": sheet_name,
                    "message": message,
                }
            raise ValidationError(message)
        return True

    def _convert_row_date(self, value, column_name, log_infos, datemode=False):
        if not value:
            return False
        date_value = convert2date(value, datemode=datemode)
        if not date_value:
            log_infos.append(
                _("%(column)s: could not read date '%(value)s'.")
                % {"column": column_name, "value": value}
            )
            return False
        return date_value.date()

    def _convert_row_number(self, value, column_name, log_infos, integer=False):
        """Read a numeric cell, accepting a decimal comma ("12,50") and
        thousands separators ("1.234,50" or "1,234.50"). Return None for an
        empty cell, so the field default applies, and log unreadable values."""
        if value is None or value is False or value == "":
            return None
        if isinstance(value, int | float):
            number = value
        else:
            text = str(value).strip().replace(" ", "")
            if not text:
                return None
            if "," in text and "." in text:
                if text.rfind(",") > text.rfind("."):
                    text = text.replace(".", "").replace(",", ".")
                else:
                    text = text.replace(",", "")
            else:
                text = text.replace(",", ".")
            try:
                number = float(text)
            except ValueError:
                log_infos.append(
                    _("%(column)s: could not read number '%(value)s'.")
                    % {"column": column_name, "value": value}
                )
                return None
        if integer:
            if number != int(number):
                log_infos.append(
                    _("%(column)s: '%(value)s' is not a whole number.")
                    % {"column": column_name, "value": value}
                )
                return None
            return int(number)
        return number

    def _read_csv(self):
        lines = []
        import_file = BytesIO(base64.decodebytes(self.data))
        # "utf-8-sig" removes the BOM added by Excel, otherwise the first
        # column name would not match (e.g. "﻿Name" instead of "Name")
        file_read = StringIO(import_file.read().decode("utf-8-sig"))
        dialect = csv.Sniffer().sniff(file_read.read(2048))
        file_read.seek(0)
        reader = csv.DictReader(
            file_read, quotechar=dialect.quotechar, delimiter=dialect.delimiter
        )
        self._check_header(reader.fieldnames)
        for entry in reader:
            line_data = self._get_line_values(entry)
            if line_data:
                lines.append((0, 0, line_data))
        return lines

    def _read_xls(self):
        lines = []
        workbook = xlrd.open_workbook(file_contents=base64.decodebytes(self.data))
        sheet_list = workbook.sheet_names()
        for sheet_name in sheet_list:
            sheet = workbook.sheet_by_name(sheet_name)
            if not sheet.nrows:
                continue
            keys = [c.value for c in sheet.row(0)]
            self._check_header(keys, sheet_name=sheet_name)
            for counter in range(1, sheet.nrows):
                row_values = sheet.row_values(counter, 0, end_colx=sheet.ncols)
                values = dict(zip(keys, row_values, strict=False))
                line_data = self._get_line_values(values, datemode=workbook.datemode)
                if line_data:
                    lines.append((0, 0, line_data))
        return lines

    def _read_xlsx(self):
        lines = []
        # data_only: read the value of formulas, not the formula itself
        workbook = openpyxl.load_workbook(
            BytesIO(base64.decodebytes(self.data)), read_only=True, data_only=True
        )
        try:
            for sheet in workbook.worksheets:
                rows = sheet.iter_rows(values_only=True)
                header = next(rows, None)
                if not header or all(cell in (None, "") for cell in header):
                    continue
                keys = [convert2xlrd(cell) for cell in header]
                self._check_header(keys, sheet_name=sheet.title)
                for row in rows:
                    row_values = [convert2xlrd(cell) for cell in row]
                    # pad short rows, xlrd always returns every column
                    row_values += [""] * (len(keys) - len(row_values))
                    values = dict(zip(keys, row_values, strict=False))
                    # dates are converted with the 1900 date system
                    line_data = self._get_line_values(values, datemode=0)
                    if line_data:
                        lines.append((0, 0, line_data))
        finally:
            workbook.close()
        return lines

    def _read_file(
        self,
    ):
        """
        Dispatch to specific method to read file content, according to its mimetype
        or file type
        """
        self.ensure_one()
        # guess mimetype from file content
        mimetype = guess_mimetype(self.data or b"")
        (file_extension, handler, req) = FILE_TYPE_DICT.get(
            mimetype, (None, None, None)
        )
        if handler:
            try:
                return getattr(self, "_read_" + file_extension)()
            except UserError:
                # file could be read but its content is not valid (e.g. header)
                raise
            except Exception:
                _logger.warning(
                    "Failed to read file '%s' using guessed mimetype %s",
                    self.filename or "<unknown>",
                    mimetype,
                )

        # fallback on file extensions as mime types can be unreliable (e.g.
        # software setting incorrect mime types, or non-installed software
        # leading to browser not sending mime types)
        if self.filename:
            p, ext = os.path.splitext(self.filename)
            ext = ext.lower()
            if ext in EXTENSIONS:
                try:
                    return getattr(self, "_read_" + ext[1:])()
                except UserError:
                    raise
                except Exception:
                    _logger.warning(
                        "Failed to read file '%s' using file extension", self.filename
                    )
        if req:
            raise UserError(
                _(
                    'Unable to load "{extension}" file: requires Python module'
                    ' "{modname}"'
                ).format(extension=file_extension, modname=req)
            )
        raise UserError(
            _("Unsupported file format, import only supports CSV, XLS and XLSX")
        )

    def action_import_file(self):
        self.ensure_one()
        self.import_line_ids.unlink()
        lines = self._read_file()
        if not lines:
            raise ValidationError(
                _("This is not a valid file.\n" "Unable to create wizard lines.")
            )
        self.import_line_ids = lines
        return True

    def action_validate(self):
        auto_commit = not getattr(threading.current_thread(), "testing", False)
        line_obj = self.env[self.import_line_ids._name]
        for wiz in self:
            wiz_lines = wiz.mapped("import_line_ids").filtered(
                lambda wl: wl.state != "done"
            )
            draft_lines = wiz_lines.filtered(lambda wl: wl.state == "draft")
            for draft_chunk_ids in split_every(wiz.split_size, draft_lines.ids):
                update_values = line_obj.browse(draft_chunk_ids).action_validate()
                wiz.write(
                    {
                        "import_line_ids": update_values,
                    }
                )
                if auto_commit:
                    self._cr.commit()  # pylint: disable=E8102
            error_lines = wiz_lines.filtered(lambda wl: wl.state == "error")
            for error_chunk_ids in split_every(wiz.split_size, error_lines.ids):
                update_values = line_obj.browse(error_chunk_ids).action_validate()
                wiz.write(
                    {
                        "import_line_ids": update_values,
                    }
                )
                if auto_commit:
                    self._cr.commit()  # pylint: disable=E8102
            rest_lines = wiz_lines.filtered(
                lambda wl: wl.state not in ("draft", "error")
            )
            for line_chunk_ids in split_every(wiz.split_size, rest_lines.ids):
                update_values = line_obj.browse(line_chunk_ids).action_validate()
                wiz.write(
                    {
                        "import_line_ids": update_values,
                    }
                )
                if auto_commit:
                    self._cr.commit()  # pylint: disable=E8102
        return True

    def action_process(self):
        auto_commit = not getattr(threading.current_thread(), "testing", False)
        line_obj = self.env[self.import_line_ids._name]
        for wiz in self:
            wiz_lines = wiz.mapped("import_line_ids").filtered(
                lambda wl: wl.state == "pass"
            )
            for line_chunk_ids in split_every(wiz.split_size, wiz_lines.ids):
                update_values = line_obj.browse(line_chunk_ids).action_process()
                wiz.write(
                    {
                        "import_line_ids": update_values,
                    }
                )
                if auto_commit:
                    self._cr.commit()  # pylint: disable=E8102
        return True

    def button_open_import_line(self):
        self.ensure_one()
        return {
            "name": _("Import Lines"),
            "type": "ir.actions.act_window",
            "res_model": self.import_line_ids._name,
            "view_mode": "list,form",
            "target": "current",
            "domain": [("import_id", "=", self.id)],
            "context": {
                "default_import_id": self.id,
            },
        }


class BaseImportLine(models.AbstractModel):
    _name = "base.import.line"
    _description = "Abstract Model for Import Lines"

    import_id = fields.Many2one(
        comodel_name="base.import",
        string="Import Wizard",
        ondelete="cascade",
        required=True,
    )
    log_info = fields.Text(
        copy=False,
    )
    state = fields.Selection(
        selection=IMPORT_STATUS,
        string="Status",
        default="2validate",
        required=True,
        readonly=True,
    )
    action = fields.Selection(
        selection=[
            ("nothing", "Nothing"),
        ],
        default="nothing",
        copy=False,
        required=True,
    )

    def _action_validate(self):
        self.ensure_one()
        return {}

    def action_validate(self):
        line_values = []
        for line in self.filtered(lambda ln: ln.state != "done"):
            line_values.append(
                (
                    1,
                    line.id,
                    line._action_validate(),
                )
            )
        return line_values

    def button_validate(self):
        auto_commit = not getattr(threading.current_thread(), "testing", False)
        pending_lines = self.filtered(lambda ln: ln.state != "done")
        for import_wiz in self.mapped("import_id"):
            wiz_lines = pending_lines.filtered(
                lambda ln, import_wiz=import_wiz: ln.import_id == import_wiz
            )
            for line_chunk_ids in split_every(import_wiz.split_size, wiz_lines.ids):
                for line in self.browse(line_chunk_ids):
                    line.write(line._action_validate())
                if auto_commit:
                    self._cr.commit()  # pylint: disable=E8102

    def _action_process(self):
        self.ensure_one()
        update_values = {}
        if self.action == "nothing":
            update_values.update(
                {
                    "state": "done",
                }
            )
        return update_values

    def action_process(self):
        line_values = []
        for line in self.filtered(lambda ln: ln.state == "pass"):
            line_values.append(
                (
                    1,
                    line.id,
                    line._action_process(),
                )
            )
        return line_values

    def button_process(self):
        auto_commit = not getattr(threading.current_thread(), "testing", False)
        pending_lines = self.filtered(lambda ln: ln.state == "pass")
        for import_wiz in self.mapped("import_id"):
            wiz_lines = pending_lines.filtered(
                lambda ln, import_wiz=import_wiz: ln.import_id == import_wiz
            )
            for line_chunk_ids in split_every(import_wiz.split_size, wiz_lines.ids):
                for line in self.browse(line_chunk_ids):
                    line.write(line._action_process())
                if auto_commit:
                    self._cr.commit()  # pylint: disable=E8102
