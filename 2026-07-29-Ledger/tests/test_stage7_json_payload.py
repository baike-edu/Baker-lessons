import importlib.util
import json
import pathlib
import unittest
from unittest import mock


ROOT = pathlib.Path(__file__).resolve().parents[1]
MODULE_PATH = ROOT / "starter_stage7.py"

spec = importlib.util.spec_from_file_location("starter_stage7_module", MODULE_PATH)
starter_stage7 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(starter_stage7)


class Stage7JsonPayloadTests(unittest.TestCase):
    def setUp(self):
        self.lines = [
            "2026-07-01 创始人投入现金 100000",
            "2026-07-02 用现金 30000 购买设备",
            "2026-07-10 完成服务收入 50000，收到现金 35000，其余 15000 记应收账款",
            "2026-07-31 计提折旧 5000",
            "2026-07-31 从银行借款 20000",
            "2026-07-31 支付利息 2000",
        ]

    def test_ready_payload_matches_the_public_api_contract(self):
        payload = starter_stage7.build_payload(self.lines)

        self.assertEqual(
            list(payload),
            [
                "schema_version",
                "status",
                "transactions",
                "unparsed_lines",
                "statements",
                "reconciliations",
                "warnings",
            ],
        )
        self.assertEqual(payload["schema_version"], "1.0")
        self.assertEqual(payload["status"], "ready")
        self.assertEqual(payload["warnings"], [])
        self.assertEqual(len(payload["transactions"]), 6)
        self.assertEqual(payload["unparsed_lines"], [])

    def test_payload_is_serializable_without_a_custom_encoder(self):
        payload = starter_stage7.build_payload(self.lines)

        rendered = json.dumps(payload, ensure_ascii=False)
        decoded = json.loads(rendered)

        self.assertEqual(
            decoded["statements"]["income_statement"]["net_income"],
            43000,
        )
        self.assertEqual(
            decoded["statements"]["cash_flow_statement"]["ending_cash"],
            123000,
        )
        self.assertTrue(
            decoded["reconciliations"][
                "assets_equal_liabilities_and_equity"
            ]["pass"]
        )

    def test_unparsed_line_sets_review_status_and_warning(self):
        payload = starter_stage7.build_payload(
            self.lines + ["这是一句无法识别的备注"]
        )

        self.assertEqual(payload["status"], "review_required")
        self.assertEqual(
            payload["warnings"][0],
            {
                "code": "unparsed_lines",
                "message": "1 input line(s) require review",
                "count": 1,
                "source_lines": [7],
            },
        )

    def test_ambiguous_amount_sets_review_status(self):
        ambiguous_lines = [
            "Revenue 50000, cash 30000, A/R 10000",
        ]

        payload = starter_stage7.build_payload(ambiguous_lines)

        self.assertEqual(payload["status"], "review_required")
        self.assertEqual(
            payload["unparsed_lines"][0]["reason"],
            "inconsistent_revenue_amounts",
        )
        self.assertEqual(payload["warnings"][0]["code"], "unparsed_lines")

    def test_failed_reconciliation_sets_review_status_and_warning(self):
        failed_check = {
            "assets_equal_liabilities_and_equity": {
                "pass": False,
                "difference": 1,
                "supporting_numbers": {
                    "total_assets": 163001,
                    "total_liabilities_and_equity": 163000,
                },
            }
        }

        with mock.patch.object(
            starter_stage7.accounting_engine,
            "build_reconciliations",
            return_value=failed_check,
        ):
            payload = starter_stage7.build_payload(self.lines)

        self.assertEqual(payload["status"], "review_required")
        self.assertEqual(
            payload["warnings"][-1],
            {
                "code": "reconciliation_failed",
                "message": "One or more reconciliation checks failed",
                "checks": ["assets_equal_liabilities_and_equity"],
            },
        )

    def test_internal_ledger_is_not_exposed_by_the_public_api(self):
        payload = starter_stage7.build_payload(self.lines)

        self.assertNotIn("ledger", payload)


if __name__ == "__main__":
    unittest.main()
