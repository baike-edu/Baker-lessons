import importlib.util
import pathlib
import unittest
from decimal import Decimal


ROOT = pathlib.Path(__file__).resolve().parents[1]
MODULE_PATH = ROOT / "starter.py"

spec = importlib.util.spec_from_file_location("starter_stage5_module", MODULE_PATH)
starter = importlib.util.module_from_spec(spec)
spec.loader.exec_module(starter)


class Stage5FinancialStatementTests(unittest.TestCase):
    def setUp(self):
        self.lines = [
            "2026-07-01 创始人投入现金 100000",
            "2026-07-02 用现金 30000 购买设备",
            "2026-07-10 完成服务收入 50000，收到现金 35000，其余 15000 记应收账款",
            "2026-07-31 计提折旧 5000",
            "2026-07-31 从银行借款 20000",
            "2026-07-31 支付利息 2000",
        ]
        self.payload = starter.build_incomplete_payload(self.lines)

    def test_income_statement_uses_preclosing_balances(self):
        statement = self.payload["statements"]["income_statement"]

        self.assertEqual(statement["revenue"], Decimal("50000"))
        self.assertEqual(statement["depreciation_expense"], Decimal("5000"))
        self.assertEqual(statement["interest_expense"], Decimal("2000"))
        self.assertEqual(statement["total_expenses"], Decimal("7000"))
        self.assertEqual(statement["net_income"], Decimal("43000"))

    def test_balance_sheet_reports_net_ppe_and_balances(self):
        statement = self.payload["statements"]["balance_sheet"]

        self.assertEqual(statement["assets"]["cash"], Decimal("123000"))
        self.assertEqual(
            statement["assets"]["accounts_receivable"], Decimal("15000")
        )
        self.assertEqual(statement["assets"]["ppe"], Decimal("30000"))
        self.assertEqual(
            statement["assets"]["accumulated_depreciation"], Decimal("5000")
        )
        self.assertEqual(statement["assets"]["net_ppe"], Decimal("25000"))
        self.assertEqual(statement["total_assets"], Decimal("163000"))
        self.assertEqual(statement["liabilities"]["debt"], Decimal("20000"))
        self.assertEqual(
            statement["equity"]["contributed_capital"], Decimal("100000")
        )
        self.assertEqual(
            statement["equity"]["retained_earnings"], Decimal("43000")
        )
        self.assertEqual(
            statement["total_liabilities_and_equity"], Decimal("163000")
        )

    def test_cash_flow_statement_classifies_and_explains_cash(self):
        statement = self.payload["statements"]["cash_flow_statement"]

        self.assertEqual(
            statement["operating_activities"],
            {
                "customer_collections": Decimal("35000"),
                "interest_paid": Decimal("-2000"),
                "net_cash_from_operating_activities": Decimal("33000"),
            },
        )
        self.assertEqual(
            statement["investing_activities"],
            {
                "equipment_purchase": Decimal("-30000"),
                "net_cash_from_investing_activities": Decimal("-30000"),
            },
        )
        self.assertEqual(
            statement["financing_activities"],
            {
                "owner_investment": Decimal("100000"),
                "debt_borrowing": Decimal("20000"),
                "net_cash_from_financing_activities": Decimal("120000"),
            },
        )
        self.assertEqual(statement["beginning_cash"], Decimal("0"))
        self.assertEqual(statement["net_change_in_cash"], Decimal("123000"))
        self.assertEqual(statement["ending_cash"], Decimal("123000"))

    def test_changed_input_amount_changes_all_linked_outputs(self):
        changed_lines = list(self.lines)
        changed_lines[2] = (
            "2026-07-10 完成服务收入 50000，"
            "收到现金 40000，其余 10000 记应收账款"
        )
        payload = starter.build_incomplete_payload(changed_lines)

        self.assertEqual(payload["ledger"]["Cash"], Decimal("128000"))
        self.assertEqual(
            payload["statements"]["balance_sheet"]["total_assets"],
            Decimal("163000"),
        )
        self.assertEqual(
            payload["statements"]["cash_flow_statement"][
                "operating_activities"
            ]["net_cash_from_operating_activities"],
            Decimal("38000"),
        )

    def test_review_required_still_blocks_all_statements(self):
        payload = starter.build_incomplete_payload(
            self.lines + ["无法识别的备注"]
        )

        self.assertEqual(payload["status"], "review_required")
        self.assertEqual(payload["statements"], starter._empty_statements())


if __name__ == "__main__":
    unittest.main()
