# Copyright 2026 Alfredo de la Fuente - AvanzOSC
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl.html).
from odoo import api, fields, models


class SaleOrder(models.Model):
    _inherit = "sale.order"

    carrier_contact_id = fields.Many2one(
        comodel_name="res.partner",
        string="Carrier",
        help=(
            "Carrier contact whose name, VAT and address are printed on the DeCA. "
            "Use a shared contact or one belonging to the transfer company."
        ),
        check_company=True,
    )
    tractor_license_plate_id = fields.Many2one(
        string="Tractor licence plate",
        comodel_name="fleet.vehicle",
        help=(
            "Current licence plate printed on the DeCA. Changes after completion "
            "retain the previous value in the printed history."
        ),
    )
    trailer_license_plate_id = fields.Many2one(
        string="Trailer licence plate",
        comodel_name="fleet.vehicle",
        help=(
            "Current licence plate printed on the DeCA. Changes after completion "
            "retain the previous value in the printed history."
        ),
    )
    special_authorization = fields.Text(
        string="Special traffic authorisations",
        help=(
            "Traffic authorisations printed on the DeCA. Changes after completion "
            "retain previous values in the printed history."
        ),
    )
    deca_weight = fields.Float(
        compute="_compute_deca_weight",
        digits=False,
        min_display_digits="Stock Weight",
        store=True,
        help=(
            "Total cargo weight in kg, excluding cancelled moves. Uses actual "
            "quantity when nonzero, otherwise planned quantity. Product weights "
            "are converted from the effective weight unit to kg. Up to six decimal "
            "places are shown; positive weights too small to display block issuance."
        ),
        compute_sudo=True,
    )
    deca_notes = fields.Text(string="DECA Notes")
    sale_import_id = fields.Many2one(
        string="From Sale Import",
        comodel_name="sale.order.import",
        copy=False,
        readonly=True,
    )

    @api.onchange("tractor_license_plate_id")
    def _onchange_tractor_license_plate_id(self):
        self.carrier_contact_id = (
            self.tractor_license_plate_id.driver_id
            if self.tractor_license_plate_id
            else False
        )

    @api.model
    def _get_hide_deca_sale_line(self):
        group = self.env.ref(
            "l10n_es_deca_oca_origin.group_hide_deca_sale_line",
            raise_if_not_found=False,
        )
        return bool(group) and group in (
            self.env.ref("base.group_user").sudo().implied_ids
        )

    @api.depends("order_line", "order_line.deca_weight")
    def _compute_deca_weight(self):
        for sale in self:
            sale.deca_weight = sum(
                line.deca_weight for line in sale.order_line if line.deca_weight > 0
            )

    def _prepare_invoice(self):
        self.ensure_one()
        values = super()._prepare_invoice()
        values.update(
            {
                "carrier_contact_id": self.carrier_contact_id.id,
                "tractor_license_plate_id": self.tractor_license_plate_id.id,
                "trailer_license_plate_id": self.trailer_license_plate_id.id,
                "special_authorization": self.special_authorization,
                "deca_weight": self.deca_weight,
                "deca_notes": self.deca_notes,
            }
        )
        return values
