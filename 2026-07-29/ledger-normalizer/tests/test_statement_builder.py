import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from statement_builder import build_payload  # noqa: E402


class StatementBuilderTests(unittest.TestCase):
    def build_example(self, filename):
        lines = (ROOT / "examples" / filename).read_text(encoding="utf-8").splitlines()
        return build_payload(lines, company="Northstar Studio", period="2026-07")

    def assert_expected_statements(self, result):
        self.assertEqual(result["status"], "ready")
        self.assertEqual(result["unparsed_lines"], [])
        income = result["statements"]["income_statement"]
        balance = result["statements"]["balance_sheet"]
        cash_flow = result["statements"]["cash_flow_statement"]
        self.assertEqual(income["net_income"], 43000)
        self.assertEqual(balance["assets"]["cash"], 123000)
        self.assertEqual(balance["assets"]["total_assets"], 163000)
        self.assertEqual(balance["total_liabilities_and_equity"], 163000)
        self.assertEqual(cash_flow["cash_flow_from_operations"], 33000)
        self.assertEqual(cash_flow["cash_flow_from_investing"], -30000)
        self.assertEqual(cash_flow["cash_flow_from_financing"], 120000)
        self.assertTrue(all(item["pass"] for item in result["reconciliations"].values()))

    def test_chinese_notes(self):
        self.assert_expected_statements(self.build_example("client_notes_zh.txt"))

    def test_english_notes(self):
        self.assert_expected_statements(self.build_example("client_notes_en.txt"))

    def test_ambiguous_line_requires_review(self):
        result = self.build_example("review_required.txt")
        self.assertEqual(result["status"], "review_required")
        self.assertEqual(len(result["unparsed_lines"]), 1)
        self.assertIn("computers", result["unparsed_lines"][0]["source_text"])

    def test_rejects_inconsistent_mixed_revenue(self):
        result = build_payload(["Revenue 50000, collected 30000 cash, recorded 10000 receivable"])
        self.assertEqual(result["status"], "review_required")
        self.assertEqual(len(result["unparsed_lines"]), 1)


if __name__ == "__main__":
    unittest.main()

