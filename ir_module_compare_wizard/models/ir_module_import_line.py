# Copyright 2024 Unai Beristan, Ana Juaristi - AvanzOSC
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl.html).

from odoo import api, fields, models
from odoo.fields import Domain
from odoo.modules.module import get_module_path
from odoo.tools.safe_eval import safe_eval


class IrModuleImportLine(models.Model):
    _name = "ir.module.import.line"
    _inherit = "base.import.line"
    _description = "Wizard lines to import module lines"

    import_id = fields.Many2one(
        comodel_name="ir.module.import",
    )
    import_module_id = fields.Many2one(
        string="Found Module",
        comodel_name="ir.module.module",
    )
    migration_category_id = fields.Many2one(
        comodel_name="migration.category",
    )
    migration_hours = fields.Float(default=10.0)
    import_module_state = fields.Selection(
        string="Database State",
        related="import_module_id.state",
        store=True,
    )
    installed_version = fields.Char(
        string="Database Version",
        related="import_module_id.installed_version",
        store=True,
    )
    license = fields.Selection(
        related="import_module_id.license",
        store=True,
    )
    action = fields.Selection(
        selection_add=[("install", "Install"), ("update", "Update")],
        ondelete={"install": "set default", "update": "set default"},
    )
    module_technical_name = fields.Char(
        string="Technical Name",
        required=True,
    )
    module_last_version = fields.Char(
        string="Last Version",
    )
    module_website = fields.Char(
        string="Website",
    )
    module_path = fields.Char(
        string="Path",
        readonly=True,
    )
    module_author = fields.Char(
        string="Author",
    )
    module_author_generic = fields.Char(
        string="Author Generic",
    )
    module_notes = fields.Char(
        string="Notes",
    )
    migrate_module = fields.Boolean(
        string="Migrate",
        default=True,
    )
    install_module = fields.Boolean(
        string="Review",
        default=False,
    )
    priority = fields.Integer()

    @api.onchange("import_module_id")
    def _onchange_import_module(self):
        for record in self:
            module_author = record.import_module_id.author
            record.module_author_generic = record.decode_generic_author(
                module_author.lower()
            )

    def decode_generic_author(self, module_author):
        module_author_generic = False
        if "Odoo Community Association (OCA)".lower() in module_author:
            module_author_generic = "Odoo Community Association (OCA)"
        elif "Odoo S.A.".lower() in module_author:
            module_author_generic = "Odoo S.A."
        elif "AvanzOSC".lower() in module_author:
            module_author_generic = "AvanzOSC"
        return module_author_generic

    def _action_validate(self):
        self.ensure_one()
        update_values = super()._action_validate()
        if not self.migration_category_id:
            migration_category = self.import_id._get_migration_category(
                self.module_technical_name
            )
            update_values["migration_category_id"] = migration_category.id
        log_infos = []
        module, log_info_module = self._check_module()
        if log_info_module:
            log_infos.append(log_info_module)
        path = False
        module_author = module and module.author or self.module_author
        if module:
            path = get_module_path(module.name, display_warning=False)
            if not path:
                log_infos.append(
                    self.env._(
                        "Module %(module_name)s not installable",
                        module_name=self.module_technical_name,
                    )
                )
        state = "error" if log_infos else "pass"
        action = "nothing"
        if state != "error":
            action = "update" if module.state == "installed" else "install"
        update_values.update(
            {
                "import_module_id": module and module.id,
                "module_author": module_author,
                "module_author_generic": self.decode_generic_author(
                    module_author.lower()
                )
                or self.module_author_generic,
                "migrate_module": (
                    False if module and state != "error" else self.migrate_module
                ),
                "module_path": path or "",
                "log_info": "\n".join(log_infos),
                "state": state,
                "action": action,
            }
        )
        return update_values

    def _check_module(self):
        self.ensure_one()
        log_info = ""
        if self.import_module_id:
            return self.import_module_id, log_info
        module_obj = self.env["ir.module.module"]
        search_domain = [("name", "=", self.module_technical_name)]
        modules = module_obj.search(search_domain)
        if not modules:
            log_info = self.env._(
                "No module %(module_name)s found.",
                module_name=self.module_technical_name,
            )
        return modules, log_info

    def button_update(self):
        self.ensure_one()
        self.import_module_id.button_immediate_upgrade()

    def button_install(self):
        self.ensure_one()
        self.import_module_id.button_immediate_install()

    def button_open_modules(self):
        modules = self.mapped("import_module_id")
        action = self.env["ir.actions.actions"]._for_xml_id("base.open_module_tree")
        action["domain"] = Domain.AND(
            [[("id", "in", modules.ids)], safe_eval(action.get("domain") or "[]")]
        )
        action["context"] = dict(self.env.context, create=False)
        return action
