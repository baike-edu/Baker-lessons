import importlib.util
import json
import pathlib
import unittest
from decimal import Decimal


ROOT = pathlib.Path(__file__).resolve().parents[1]
MODULE_PATH = ROOT / "starter.py"

spec = importlib.util.spec_from_file_location("starter_stage4_module", MODULE_PATH)
starter = importlib.util.module_from_spec(spec)
spec.loader.exec_module(starter)


class Stage4AccountBalanceTests(unittest.TestCase):
    def setUp(self):
        self.lines = [
            "2026-07-01 创始人投入现金 100000",
            "2026-07-02 用现金 30000 购买设备",
            "2026-07-10 完成服务收入 50000，收到现金 35000，其余 15000 记应收账款",
            "2026-07-31 计提折旧 5000",
            "2026-07-31 从银行借款 20000",
            "2026-07-31 支付利息 2000",
        ]

    def test_posts_normal_balances_and_closes_temporary_accounts(self):
        payload = starter.build_incomplete_payload(self.lines)

        self.assertEqual(
            payload["ledger"],
            {
                "Cash": Decimal("123000"),
                "Accounts Receivable": Decimal("15000"),
                "PPE": Decimal("30000"),
                "Debt": Decimal("20000"),
                "Contributed Capital": Decimal("100000"),
                "Retained Earnings": Decimal("43000"),
                "Revenue": Decimal("0"),
                "Depreciation Expense": Decimal("0"),
                "Interest Expense": Decimal("0"),
                "Accumulated Depreciation": Decimal("5000"),
            },
        )
        self.assertEqual(starter.net_ppe_balance(payload["ledger"]), Decimal("25000"))

    def test_can_inspect_pre_closing_revenue_and_expenses(self):
        payload = starter.build_incomplete_payload(self.lines)
        ledger = starter.calculate_account_balances(
            payload["transactions"], close_accounts=False
        )

        self.assertEqual(ledger["Revenue"], Decimal("50000"))
        self.assertEqual(ledger["Depreciation Expense"], Decimal("5000"))
        self.assertEqual(ledger["Interest Expense"], Decimal("2000"))
        self.assertEqual(ledger["Retained Earnings"], Decimal("0"))

    def test_decimal_posting_avoids_binary_float_arithmetic(self):
        entry = {
            "debits": [{"account": "Cash", "amount": 0.1}],
            "credits": [{"account": "Debt", "amount": 0.1}],
        }
        ledger = starter.create_ledger()
        starter.apply_journal_entry(ledger, entry)

        self.assertEqual(ledger["Cash"], Decimal("0.1"))
        self.assertEqual(ledger["Debt"], Decimal("0.1"))

    def test_review_required_does_not_publish_a_partial_ledger(self):
        payload = starter.build_incomplete_payload(
            self.lines + ["这是一句无法识别的备注"]
        )

        self.assertEqual(payload["status"], "review_required")
        self.assertEqual(payload["ledger"], {})

    def test_payload_remains_json_serializable_at_output_boundary(self):
        payload = starter.build_incomplete_payload(self.lines)
        rendered = json.dumps(payload, default=starter._json_decimal)

        self.assertIn('"Retained Earnings": 43000', rendered)


if __name__ == "__main__":
    unittest.main()
