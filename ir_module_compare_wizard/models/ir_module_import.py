# Copyright 2024 Unai Beristan, Ana Juaristi - AvanzOSC
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl.html).

from odoo import fields, models, release
from odoo.fields import Domain
from odoo.tools.safe_eval import safe_eval

from odoo.addons.base_import_wizard.models.base_import import check_number, convert2str


class IrModuleImport(models.Model):
    _name = "ir.module.import"
    _inherit = "base.import"
    _description = "Wizard to compare modules"

    def _default_is_enterprise(self):
        return release.version_info[5] == "e"

    import_line_ids = fields.One2many(
        comodel_name="ir.module.import.line",
    )
    module_count = fields.Integer(
        string="# Modules",
        compute="_compute_module_count",
    )
    installed_module_count = fields.Integer(
        string="# Additional Modules",
        compute="_compute_installed_count",
    )
    is_enterprise = fields.Boolean(
        default=lambda self: self._default_is_enterprise(),
    )
    old_version = fields.Selection(
        selection=[
            ("v8", "v8"),
            ("v9", "v9"),
            ("v10", "v10"),
            ("v11", "v11"),
            ("v12", "v12"),
            ("v13", "v13"),
            ("v14", "v14"),
            ("v15", "v15"),
            ("v16", "v16"),
            ("v17", "v17"),
            ("v18", "v18"),
            ("v19", "v19"),
        ],
        string="Origin Version",
    )
    partner_id = fields.Many2one(
        comodel_name="res.partner",
    )

    def _compute_module_count(self):
        for record in self:
            record.module_count = len(record.mapped("import_line_ids.import_module_id"))

    def _compute_installed_count(self):
        module_obj = self.env["ir.module.module"]
        action = self.env["ir.actions.actions"]._for_xml_id("base.open_module_tree")
        for record in self:
            modules = record.mapped("import_line_ids.import_module_id")
            domain = Domain.AND(
                [
                    [("id", "not in", modules.ids), ("state", "=", "installed")],
                    safe_eval(action.get("domain") or "[]"),
                ]
            )
            additional_count = module_obj.search_count(domain)
            record.installed_module_count = additional_count

    def _get_line_values(self, row_values, datemode=False):
        self.ensure_one()
        values = super()._get_line_values(row_values, datemode=datemode)
        if row_values:
            module_technical_name = row_values.get(
                self.env._("Technical Name"),
                row_values.get(
                    "Technical Name",
                    row_values.get(
                        self.env._("Module Name"), row_values.get("Module Name", "")
                    ),
                ),
            )
            if not module_technical_name:
                return {}
            module_last_version = row_values.get(
                self.env._("Installed Version"),
                row_values.get(
                    "Installed Version",
                    row_values.get(
                        self.env._("Latest Version"),
                        row_values.get("Latest Version", ""),
                    ),
                ),
            )
            module_website = row_values.get(
                self.env._("Website"), row_values.get("Website", "")
            )
            module_author = row_values.get(
                self.env._("Author"), row_values.get("Author", "")
            )
            module_notes = row_values.get(
                self.env._("Notes"), row_values.get("Notes", "")
            )
            module_author_generic = row_values.get(
                self.env._("Module Author Generic"),
                row_values.get("Module Author Generic", ""),
            )
            priority = row_values.get(
                self.env._("Priority"), row_values.get("Priority", 0)
            )
            migrate_module = row_values.get(
                self.env._("Migrate Module"), row_values.get("Migrate Module", True)
            )
            install_module = row_values.get(
                self.env._("Install Module"), row_values.get("Install Module", True)
            )
            log_info = ""
            migration_category = self._get_migration_category(module_technical_name)
            values.update(
                {
                    "migration_category_id": migration_category.id,
                    "module_technical_name": module_technical_name,
                    "module_last_version": convert2str(module_last_version),
                    "module_website": convert2str(module_website),
                    "module_author": convert2str(module_author),
                    "module_notes": convert2str(module_notes),
                    "module_author_generic": convert2str(module_author_generic),
                    "priority": check_number(priority),
                    "migrate_module": bool(migrate_module),
                    "install_module": bool(install_module),
                    "log_info": log_info,
                }
            )
        return values

    def _get_migration_category(self, module_technical_name):
        migration_category_obj = self.env["migration.category"]
        module_technical_name = convert2str(module_technical_name)
        migration_category_name = module_technical_name.split("_")[0]
        cond = [("name", "=", migration_category_name)]
        migration_category = migration_category_obj.search(cond)
        if not migration_category:
            migration_category = migration_category_obj.sudo().create(
                {"name": migration_category_name}
            )
        return migration_category

    def button_open_modules(self):
        self.ensure_one()
        return self.import_line_ids.button_open_modules()

    def button_open_additional_modules(self):
        self.ensure_one()
        modules = self.mapped("import_line_ids.import_module_id")
        action = self.env["ir.actions.actions"]._for_xml_id("base.open_module_tree")
        action["domain"] = Domain.AND(
            [
                [("id", "not in", modules.ids), ("state", "=", "installed")],
                safe_eval(action.get("domain") or "[]"),
            ]
        )
        action["context"] = dict(self.env.context, create=False)
        return action

    def action_validate(self):
        self.env["ir.module.module"].update_list()
        return super().action_validate()
