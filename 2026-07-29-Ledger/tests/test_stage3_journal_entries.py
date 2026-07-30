import importlib.util
import pathlib
import unittest
from unittest import mock

ROOT = pathlib.Path(__file__).resolve().parents[1]
MODULE_PATH = ROOT / "starter.py"

spec = importlib.util.spec_from_file_location("starter_stage3_module", MODULE_PATH)
starter = importlib.util.module_from_spec(spec)
spec.loader.exec_module(starter)


class Stage3JournalEntryTests(unittest.TestCase):
    def setUp(self):
        self.lines = [
            "2026-07-01 创始人投入现金 100000",
            "2026-07-02 用现金 30000 购买设备",
            "2026-07-10 完成服务收入 50000，收到现金 35000，其余 15000 记应收账款",
            "2026-07-31 计提折旧 5000",
            "2026-07-31 从银行借款 20000",
            "2026-07-31 支付利息 2000",
        ]

    def test_maps_every_supported_transaction_to_expected_postings(self):
        payload = starter.build_incomplete_payload(self.lines)
        entries = {
            transaction["type"]: transaction["journal_entry"]
            for transaction in payload["transactions"]
        }

        self.assertEqual(
            entries["owner_investment"],
            {
                "debits": [{"account": "Cash", "amount": 100000.0}],
                "credits": [
                    {"account": "Contributed Capital", "amount": 100000.0}
                ],
            },
        )
        self.assertEqual(
            entries["equipment_purchase_cash"],
            {
                "debits": [{"account": "PPE", "amount": 30000.0}],
                "credits": [{"account": "Cash", "amount": 30000.0}],
            },
        )
        self.assertEqual(
            entries["revenue_mixed"],
            {
                "debits": [
                    {"account": "Cash", "amount": 35000.0},
                    {"account": "Accounts Receivable", "amount": 15000.0},
                ],
                "credits": [{"account": "Revenue", "amount": 50000.0}],
            },
        )
        self.assertEqual(
            entries["depreciation"],
            {
                "debits": [
                    {"account": "Depreciation Expense", "amount": 5000.0}
                ],
                "credits": [
                    {"account": "Accumulated Depreciation", "amount": 5000.0}
                ],
            },
        )
        self.assertEqual(
            entries["debt_borrowing"],
            {
                "debits": [{"account": "Cash", "amount": 20000.0}],
                "credits": [{"account": "Debt", "amount": 20000.0}],
            },
        )
        self.assertEqual(
            entries["interest_paid"],
            {
                "debits": [
                    {"account": "Interest Expense", "amount": 2000.0}
                ],
                "credits": [{"account": "Cash", "amount": 2000.0}],
            },
        )

    def test_every_transaction_is_balanced_and_uses_approved_accounts(self):
        payload = starter.build_incomplete_payload(self.lines)

        self.assertEqual(payload["status"], "ready")
        for transaction in payload["transactions"]:
            entry = transaction["journal_entry"]
            debit_total = sum(posting["amount"] for posting in entry["debits"])
            credit_total = sum(posting["amount"] for posting in entry["credits"])

            self.assertEqual(debit_total, credit_total)
            self.assertTrue(starter.validate_journal_entry(entry))
            for side in ("debits", "credits"):
                for posting in entry[side]:
                    self.assertIn(
                        posting["account"],
                        starter.CHART_OF_ACCOUNTS,
                    )

    def test_rejects_unknown_accounts_and_unbalanced_entries(self):
        unapproved_account = {
            "debits": [{"account": "Crypto", "amount": 100.0}],
            "credits": [{"account": "Cash", "amount": 100.0}],
        }
        unbalanced = {
            "debits": [{"account": "Cash", "amount": 100.0}],
            "credits": [{"account": "Debt", "amount": 90.0}],
        }

        self.assertFalse(starter.validate_journal_entry(unapproved_account))
        self.assertFalse(starter.validate_journal_entry(unbalanced))

    def test_journal_failure_requires_review_and_blocks_statements(self):
        invalid_entry = {
            "debits": [{"account": "Cash", "amount": 100000.0}],
            "credits": [{"account": "Contributed Capital", "amount": 1.0}],
        }

        with mock.patch.object(
            starter,
            "create_journal_entry",
            return_value=invalid_entry,
        ):
            payload = starter.build_incomplete_payload([self.lines[0]])

        self.assertEqual(payload["status"], "review_required")
        self.assertTrue(payload["transactions"][0]["requires_review"])
        self.assertEqual(
            payload["transactions"][0]["review_reason"],
            "unbalanced_journal_entry",
        )
        self.assertEqual(
            payload["statements"],
            {
                "income_statement": {},
                "balance_sheet": {},
                "cash_flow_statement": {},
            },
        )


if __name__ == "__main__":
    unittest.main()
