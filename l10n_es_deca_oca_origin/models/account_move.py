from odoo import api, fields, models

# DECA fields and filters of the invoice list and search views
DECA_VIEW_NODES = (
    "carrier_contact_id",
    "tractor_license_plate_id",
    "trailer_license_plate_id",
    "special_authorization",
    "deca_weight",
    "carrier_contact",
    "tractor_license_plate",
    "trailer_license_plate",
)


class AccountMove(models.Model):
    _inherit = "account.move"

    show_deca_invoice = fields.Boolean(
        string="Show DECA information",
        compute="_compute_show_deca_invoice",
        default=lambda self: self._get_show_deca_invoice(),
    )
    carrier_contact_id = fields.Many2one(
        comodel_name="res.partner",
        string="Carrier contact",
        help=(
            "Carrier contact whose name, VAT and address are printed on the DeCA. "
            "Use a shared contact or one belonging to the transfer company."
        ),
        check_company=True,
    )
    tractor_license_plate_id = fields.Many2one(
        string="Main vehicle or tractor licence plate",
        comodel_name="fleet.vehicle",
        help=(
            "Current licence plate printed on the DeCA. Changes after completion "
            "retain the previous value in the printed history."
        ),
    )
    trailer_license_plate_id = fields.Many2one(
        string="Trailer or semi-trailer licence plate",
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
        digits=False,
        min_display_digits="Stock Weight",
        help=(
            "Total cargo weight in kg, excluding cancelled moves. Uses actual "
            "quantity when nonzero, otherwise planned quantity. Product weights "
            "are converted from the effective weight unit to kg. Up to six decimal "
            "places are shown; positive weights too small to display block issuance."
        ),
    )
    deca_notes = fields.Text(string="DECA Notes")

    @api.model
    def _get_show_deca_invoice(self):
        return (
            self.env["ir.config_parameter"]
            .sudo()
            .get_param("l10n_es_deca_oca_origin.show_deca_invoice")
            == "True"
        )

    @api.depends("company_id")
    def _compute_show_deca_invoice(self):
        self.show_deca_invoice = self._get_show_deca_invoice()

    @api.model
    def _get_view_cache_key(self, view_id=None, view_type="form", **options):
        key = super()._get_view_cache_key(view_id, view_type, **options)
        return key + (self._get_show_deca_invoice(),)

    @api.model
    def _get_view(self, view_id=None, view_type="form", **options):
        """List columns and search filters cannot depend on a record field, so
        they are removed from the view when the setting is disabled."""
        arch, view = super()._get_view(view_id, view_type, **options)
        if view_type in ("list", "search") and not self._get_show_deca_invoice():
            for node in arch.xpath("//field | //filter"):
                if node.get("name") in DECA_VIEW_NODES or "place_of_" in node.get(
                    "filter_domain", ""
                ):
                    node.getparent().remove(node)
        return arch, view
