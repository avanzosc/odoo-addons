# Copyright 2026 AvanzOSC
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
        cls.company_a = cls.company_data["company"]
        cls.company_data_b = cls.setup_other_company()
        cls.company_b = cls.company_data_b["company"]
        cls.historical_obj = cls.env["res.partner.historical.risk"]
        cls.types = cls.env["sale.order.type"].create(
            [
                {"name": "Type 1", "company_id": False},
                {"name": "Type 2", "company_id": False},
            ]
        )
        cls.partner = cls.env["res.partner"].create({"name": "Shared customer"})
        cls.partner_b = cls.env["res.partner"].create(
            {"name": "Customer B", "company_id": cls.company_b.id}
        )
        cls._create_open_invoice(cls.partner, cls.company_data, 100)
        cls._create_open_invoice(cls.partner, cls.company_data_b, 250)
        cls._create_open_invoice(cls.partner_b, cls.company_data_b, 400)

    @classmethod
    def _create_open_invoice(cls, partner, company_data, amount):
        company = company_data["company"]
        invoice = (
            cls.env["account.move"]
            .with_company(company)
            .create(
                {
                    "move_type": "out_invoice",
                    "partner_id": partner.id,
                    "invoice_date": fields.Date.today(),
                    "journal_id": company_data["default_journal_sale"].id,
                    "invoice_line_ids": [
                        (
                            0,
                            0,
                            {
                                "name": "Line",
                                "price_unit": amount,
                                "account_id": company_data[
                                    "default_account_revenue"
                                ].id,
                                "tax_ids": [],
                            },
                        )
                    ],
                }
            )
        )
        invoice.action_post()

    def _get_risks(self, partner):
        records = self.historical_obj.search([("partner_id", "=", partner.id)])
        self.assertEqual(len(records), len(records.company_id))
        return {record.company_id: record.risk_total_amount for record in records}

    def test_cron_risk_by_company(self):
        self.env["res.partner"].with_context(
            allowed_company_ids=self.company_a.ids
        ).sudo().cron_create_historical_risk()
        risks = self._get_risks(self.partner)
        self.assertAlmostEqual(risks[self.company_a], 100)
        self.assertAlmostEqual(risks[self.company_b], 250)
        risks = self._get_risks(self.partner_b)
        self.assertEqual(list(risks), [self.company_b])
        self.assertAlmostEqual(risks[self.company_b], 400)

    def test_manual_only_active_companies(self):
        self.partner.with_context(
            allowed_company_ids=self.company_b.ids
        )._create_historical_risk()
        risks = self._get_risks(self.partner)
        self.assertEqual(list(risks), [self.company_b])
        self.assertAlmostEqual(risks[self.company_b], 250)

    def test_snapshot_keeps_values(self):
        parent = self.env["res.partner"].create({"name": "Parent", "is_company": True})
        partner = self.partner.with_context(allowed_company_ids=self.company_a.ids)
        partner.sale_type = self.types[0]
        partner._create_historical_risk()
        record = self.historical_obj.search([("partner_id", "=", partner.id)])
        partner.write({"sale_type": self.types[1].id, "parent_id": parent.id})
        self.env.flush_all()
        self.env.invalidate_all()
        self.assertEqual(partner.commercial_partner_id, parent)
        self.assertEqual(record.sale_type, self.types[0])
        self.assertEqual(record.commercial_partner_id, self.partner)
        self.assertEqual(record.company_id, self.company_a)

    def test_cron_only_relevant_partners(self):
        child, no_risk, policy = self.env["res.partner"].create(
            [
                {"name": "Child", "parent_id": self.partner.id},
                {"name": "No risk"},
                {
                    "name": "Policy",
                    "credit_policy_amount": 500,
                    "company_id": self.company_a.id,
                },
            ]
        )
        self.env["res.partner"].sudo().cron_create_historical_risk()
        self.assertFalse(self._get_risks(child))
        self.assertFalse(self._get_risks(no_risk))
        self.assertEqual(self._get_risks(policy), {self.company_a: -500})
        self.assertTrue(self._get_risks(self.partner))

    def test_access(self):
        for group in ("account.group_account_manager", "account.group_account_user"):
            user = new_test_user(
                self.env,
                login=f"historical_{group}",
                groups=f"base.group_user,{group}",
                company_id=self.company_a.id,
                company_ids=[(6, 0, self.company_a.ids)],
            )
            partner = self.partner.copy()
            partner.with_user(user).with_context(
                allowed_company_ids=self.company_a.ids
            )._create_historical_risk()
            record = self.historical_obj.with_user(user).search(
                [("partner_id", "=", partner.id)]
            )
            self.assertEqual(len(record), 1)
            with self.assertRaises(AccessError):
                record.write({"risk_total_amount": 1})
            with self.assertRaises(AccessError):
                record.unlink()
            with self.assertRaises(AccessError):
                record.create({"partner_id": partner.id})

    def test_access_internal_user(self):
        user = new_test_user(
            self.env, login="historical_internal", groups="base.group_user"
        )
        with self.assertRaises(AccessError):
            self.partner.with_user(user)._create_historical_risk()
        with self.assertRaises(AccessError):
            self.env["res.partner"].with_user(user).cron_create_historical_risk()

    def test_delete_partner(self):
        partner = self.env["res.partner"].create({"name": "To delete"})
        partner._create_historical_risk()
        record = self.historical_obj.search([("partner_id", "=", partner.id)])
        self.assertTrue(record)
        partner.unlink()
        self.assertFalse(record.exists())

    def test_same_day_snapshot_is_updated(self):
        partner = self.partner.with_context(allowed_company_ids=self.company_a.ids)
        partner._create_historical_risk()
        self._create_open_invoice(self.partner, self.company_data, 50)
        partner._create_historical_risk()
        self.assertEqual(self._get_risks(self.partner), {self.company_a: 150})

    def test_latest_snapshot(self):
        partner = self.env["res.partner"].create(
            {
                "name": "Policy",
                "credit_policy_amount": 500,
                "company_id": self.company_a.id,
            }
        )
        domain = [("partner_id", "=", partner.id)]
        cron_obj = self.env["res.partner"].sudo()
        for date in ("2026-01-01", "2026-01-08"):
            with freeze_time(date):
                cron_obj.cron_create_historical_risk()
        first, second = self.historical_obj.search(domain, order="date")
        self.assertFalse(first.is_latest)
        self.assertTrue(second.is_latest)
        for leaf, expected in (
            (("is_latest", "=", True), second),
            (("is_latest", "!=", True), first),
            (("is_latest", "=", False), first),
        ):
            self.assertEqual(self.historical_obj.search(domain + [leaf]), expected)
        # The change to 0 is stored only once
        partner.credit_policy_amount = 0
        for date in ("2026-01-15", "2026-01-22"):
            with freeze_time(date):
                cron_obj.cron_create_historical_risk()
        records = self.historical_obj.search(domain, order="date")
        self.assertEqual(len(records), 3)
        self.assertEqual(records[-1].risk_total_amount, 0)
        self.assertTrue(records[-1].is_latest)

    def test_with_risk_filter(self):
        self.partner.credit_policy_amount = 100
        policy = self.env["res.partner"].create(
            {"name": "Policy", "credit_policy_amount": 500}
        )
        (self.partner + policy).with_context(
            allowed_company_ids=self.company_a.ids
        )._create_historical_risk()
        records = self.historical_obj.search(
            [
                ("partner_id", "in", (self.partner + policy).ids),
                ("risk_sum", "!=", 0),
            ]
        )
        self.assertEqual(records.partner_id, self.partner)
        self.assertEqual(records.risk_total_amount, 0)
        self.assertEqual(records.risk_sum, 100)
