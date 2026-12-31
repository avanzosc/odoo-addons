# Copyright 2026 Oihane Crucelaegui - AvanzOSC
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl.html).

from freezegun import freeze_time

from odoo import fields
from odoo.exceptions import AccessError
from odoo.tests import new_test_user, tagged

from odoo.addons.account.tests.common import AccountTestInvoicingCommon


@tagged("post_install", "-at_install")
class TestResPartnerHistoricalRisk(AccountTestInvoicingCommon):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.historical_model = cls.env["res.partner.historical.risk"]
        cls.company = cls.company_data["company"]
        cls.other_company = cls.env["res.company"].create({"name": "Other Company"})
        cls.sale_type = cls.env["sale.order.type"].create({"name": "Test Type"})
        cls.partner = cls.env["res.partner"].create(
            {
                "name": "Risk Partner",
                "is_company": True,
                "company_id": cls.company.id,
                "sale_type": cls.sale_type.id,
                "credit_policy_amount": 300.0,
            }
        )
        cls.contact = cls.env["res.partner"].create(
            {"name": "Risk Contact", "parent_id": cls.partner.id}
        )
        cls.partner_no_company = cls.env["res.partner"].create(
            {"name": "Shared Partner", "company_id": False}
        )
        cls.partner_other_company = cls.env["res.partner"].create(
            {"name": "Foreign Partner", "company_id": cls.other_company.id}
        )
        cls.accountant = new_test_user(
            cls.env,
            login="historical_risk_accountant",
            groups="account.group_account_user,base.group_partner_manager",
            company_id=cls.company.id,
            company_ids=[(6, 0, cls.company.ids)],
        )
        cls.internal_user = new_test_user(
            cls.env,
            login="historical_risk_internal",
            groups="base.group_user",
            company_id=cls.company.id,
            company_ids=[(6, 0, cls.company.ids)],
        )

    @classmethod
    def _get_historical(cls, partners):
        return cls.historical_model.sudo().search(
            [("partner_id", "in", partners.ids)], order="id"
        )

    @classmethod
    def _create_invoice(cls, amount):
        return cls.init_invoice(
            "out_invoice",
            partner=cls.partner,
            invoice_date=fields.Date.today(),
            amounts=[amount],
            taxes=[],
            post=True,
        )

    def test_historical_risk_values(self):
        self._create_invoice(1000.0)
        # The snapshot date is always today: freeze_time sets a fixed "today" inside
        # the block, so the expected date does not depend on when the test is run.
        with freeze_time("2026-03-10"):
            self.partner._create_historical_risk()
        historical = self._get_historical(self.partner)
        self.assertRecordValues(
            historical,
            [
                {
                    "partner_id": self.partner.id,
                    "commercial_partner_id": self.partner.id,
                    "company_id": self.company.id,
                    "sale_type": self.sale_type.id,
                    "date": fields.Date.to_date("2026-03-10"),
                    "credit_policy_amount": 300.0,
                    # 1000 invoiced - 300 covered by the credit policy
                    "risk_total_amount": 700.0,
                }
            ],
        )

    def test_historical_risk_vals_single_partner(self):
        with self.assertRaises(ValueError):
            (self.partner | self.contact)._historical_risk_vals()

    def test_contact_commercial_partner(self):
        self.contact._create_historical_risk()
        historical = self._get_historical(self.contact)
        self.assertEqual(len(historical), 1)
        self.assertEqual(historical.commercial_partner_id, self.partner)

    def test_previous_amounts_are_kept(self):
        """A later change of the risk must not alter the existing snapshots."""
        self._create_invoice(1000.0)
        # Two different frozen dates simulate two weekly runs of the cron, without
        # having to write the date (readonly) by hand.
        with freeze_time("2026-03-10"):
            self.partner._create_historical_risk()
        self._create_invoice(500.0)
        self.partner.credit_policy_amount = 100.0
        with freeze_time("2026-03-17"):
            self.partner._create_historical_risk()
        self.assertRecordValues(
            self._get_historical(self.partner),
            [
                {
                    "date": fields.Date.to_date("2026-03-10"),
                    "credit_policy_amount": 300.0,
                    "risk_total_amount": 700.0,
                },
                {
                    "date": fields.Date.to_date("2026-03-17"),
                    "credit_policy_amount": 100.0,
                    "risk_total_amount": 1400.0,
                },
            ],
        )

    def test_cron_only_active_partners(self):
        archived = self.env["res.partner"].create(
            {"name": "Archived Partner", "active": False}
        )
        partners = self.partner | self.contact | self.partner_no_company
        cron = self.env.ref(
            "res_partner_historical_risk.ir_cron_create_historical_risk"
        )
        cron.sudo().method_direct_trigger()
        historical = self._get_historical(partners | archived)
        self.assertEqual(len(historical), len(partners))
        self.assertEqual(historical.partner_id, partners)

    def test_server_action_selected_partners(self):
        action = self.env.ref(
            "res_partner_historical_risk.action_create_historical_risk"
        )
        self.assertEqual(action.binding_model_id.model, "res.partner")
        selected = self.partner | self.partner_no_company
        action.with_user(self.accountant).with_context(
            active_model="res.partner", active_ids=selected.ids
        ).run()
        historical = self._get_historical(selected | self.contact)
        self.assertEqual(len(historical), len(selected))
        self.assertEqual(historical.partner_id, selected)

    def test_internal_user_access(self):
        self.partner._create_historical_risk()
        with self.assertRaises(AccessError):
            self.historical_model.with_user(self.internal_user).search([])
        with self.assertRaises(AccessError):
            self.partner.with_user(self.internal_user)._create_historical_risk()

    def test_company_rule(self):
        partners = self.partner | self.partner_no_company | self.partner_other_company
        (self.partner | self.partner_no_company)._create_historical_risk()
        self.partner_other_company.sudo().with_company(
            self.other_company
        )._create_historical_risk()
        historical = self._get_historical(partners)
        self.assertEqual(len(historical), 3)
        domain = [("id", "in", historical.ids)]
        visible = self.historical_model.with_user(self.accountant).search(domain)
        self.assertEqual(
            visible.sudo().partner_id, self.partner | self.partner_no_company
        )
        self.accountant.sudo().company_ids |= self.other_company
        visible = (
            self.historical_model.with_user(self.accountant)
            .with_context(allowed_company_ids=(self.company | self.other_company).ids)
            .search(domain)
        )
        self.assertEqual(visible, historical)
