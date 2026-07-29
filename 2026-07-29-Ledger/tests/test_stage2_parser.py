import importlib.util
import pathlib
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
MODULE_PATH = ROOT / "starter.py"

spec = importlib.util.spec_from_file_location("starter_stage2_module", MODULE_PATH)
starter = importlib.util.module_from_spec(spec)
spec.loader.exec_module(starter)


class Stage2ParserTests(unittest.TestCase):
    def test_remove_date_only_removes_a_leading_date(self):
        self.assertEqual(
            starter.remove_date("2026-07-10 收入 1,234.56"),
            "收入 1,234.56",
        )
        self.assertEqual(
            starter.remove_date("收入日期为 2026-07-10，金额 100"),
            "收入日期为 2026-07-10，金额 100",
        )

    def test_extract_amounts_supports_commas_decimals_and_revenue_parts(self):
        text = (
            "2026-07-10 完成服务收入 50,000.50，"
            "收到现金 30,000.25，其余 20,000.25 记应收账款"
        )

        self.assertEqual(
            starter.extract_amounts(text),
            {
                "total": 50000.5,
                "cash": 30000.25,
                "accounts_receivable": 20000.25,
            },
        )

    def test_validate_transaction_rejects_an_inconsistent_revenue_split(self):
        transaction = {
            "type": "revenue_mixed",
            "amounts": {
                "total": 50000.0,
                "cash": 30000.0,
                "accounts_receivable": 10000.0,
            },
        }

        self.assertFalse(starter.validate_transaction(transaction))

    def test_extract_amounts_supports_amounts_before_labels(self):
        text = "Revenue 50,000.00, 30,000.00 cash, 20,000.00 A/R"

        self.assertEqual(
            starter.extract_amounts(text),
            {
                "total": 50000.0,
                "cash": 30000.0,
                "accounts_receivable": 20000.0,
            },
        )

    def test_invalid_line_is_rejected_with_traceability(self):
        lines = [
            "",
            "  Revenue 50,000, cash 30,000, A/R 10,000  ",
        ]

        payload = starter.build_incomplete_payload(lines)

        self.assertEqual(payload["transactions"], [])
        self.assertEqual(payload["status"], "review_required")
        self.assertEqual(
            payload["unparsed_lines"],
            [
                {
                    "source_line": 2,
                    "source_text": lines[1],
                    "reason": "inconsistent_revenue_amounts",
                }
            ],
        )

    def test_valid_revenue_keeps_original_text_and_line_number(self):
        lines = [
            "# heading",
            "  Revenue 50,000, cash 30,000, A/R 20,000  ",
        ]

        payload = starter.build_incomplete_payload(lines)
        transaction = payload["transactions"][0]

        self.assertEqual(transaction["source_line"], 2)
        self.assertEqual(transaction["source_text"], lines[1])
        self.assertEqual(
            transaction["amounts"],
            {
                "total": 50000.0,
                "cash": 30000.0,
                "accounts_receivable": 20000.0,
            },
        )
        self.assertEqual(payload["status"], "ready")


if __name__ == "__main__":
    unittest.main()
