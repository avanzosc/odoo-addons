from odoo import fields, models


class ResConfigSettings(models.TransientModel):
    _inherit = "res.config.settings"

    show_deca_invoice = fields.Boolean(
        string="Show DECA information on invoices",
        config_parameter="l10n_es_deca_oca_origin.show_deca_invoice",
    )
    group_hide_deca_sale_line = fields.Boolean(
        string="Hide DECA fields on sale order lines",
        implied_group="l10n_es_deca_oca_origin.group_hide_deca_sale_line",
    )
