import copy
import importlib.util
import pathlib
import unittest
from decimal import Decimal


ROOT = pathlib.Path(__file__).resolve().parents[1]
MODULE_PATH = ROOT / "starter.py"

spec = importlib.util.spec_from_file_location("starter_stage6_module", MODULE_PATH)
starter = importlib.util.module_from_spec(spec)
spec.loader.exec_module(starter)


class Stage6ReconciliationTests(unittest.TestCase):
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

    def test_all_reconciliations_pass_with_explicit_evidence(self):
        reconciliations = self.payload["reconciliations"]

        self.assertEqual(self.payload["status"], "ready")
        self.assertEqual(
            set(reconciliations),
            {
                "assets_equal_liabilities_and_equity",
                "ending_cash_reconciliation",
                "operating_cash_flow_reconciliation",
                "journal_entries_balanced",
            },
        )
        for check in reconciliations.values():
            self.assertTrue(check["pass"])
            self.assertEqual(check["difference"], Decimal("0"))
            self.assertIn("supporting_numbers", check)

    def test_balance_sheet_and_cash_checks_show_formula_inputs(self):
        reconciliations = self.payload["reconciliations"]
        balance_numbers = reconciliations[
            "assets_equal_liabilities_and_equity"
        ]["supporting_numbers"]
        cash_numbers = reconciliations["ending_cash_reconciliation"][
            "supporting_numbers"
        ]

        self.assertEqual(balance_numbers["total_assets"], Decimal("163000"))
        self.assertEqual(
            balance_numbers["total_liabilities_and_equity"],
            Decimal("163000"),
        )
        self.assertEqual(cash_numbers["beginning_cash"], Decimal("0"))
        self.assertEqual(
            cash_numbers["operating_cash_flow"], Decimal("33000")
        )
        self.assertEqual(
            cash_numbers["investing_cash_flow"], Decimal("-30000")
        )
        self.assertEqual(
            cash_numbers["financing_cash_flow"], Decimal("120000")
        )
        self.assertEqual(cash_numbers["ending_cash"], Decimal("123000"))

    def test_indirect_cfo_check_uses_net_income_depreciation_and_ar(self):
        supporting = self.payload["reconciliations"][
            "operating_cash_flow_reconciliation"
        ]["supporting_numbers"]

        self.assertEqual(supporting["net_income"], Decimal("43000"))
        self.assertEqual(supporting["depreciation"], Decimal("5000"))
        self.assertEqual(
            supporting["increase_in_accounts_receivable"], Decimal("15000")
        )
        self.assertEqual(
            supporting["expected_operating_cash_flow"], Decimal("33000")
        )

    def test_every_transaction_has_its_own_debit_credit_check(self):
        journal_check = self.payload["reconciliations"][
            "journal_entries_balanced"
        ]
        transaction_checks = journal_check["supporting_numbers"][
            "transaction_checks"
        ]

        self.assertEqual(
            len(transaction_checks),
            len(self.payload["transactions"]),
        )
        self.assertTrue(all(check["pass"] for check in transaction_checks))
        self.assertTrue(
            all(
                check["debits"] == check["credits"]
                for check in transaction_checks
            )
        )

    def test_changed_amount_recalculates_totals_without_hard_coding(self):
        changed_lines = list(self.lines)
        changed_lines[2] = (
            "2026-07-10 完成服务收入 60000，"
            "收到现金 40000，其余 20000 记应收账款"
        )
        payload = starter.build_incomplete_payload(changed_lines)

        self.assertEqual(
            payload["statements"]["income_statement"]["net_income"],
            Decimal("53000"),
        )
        self.assertEqual(
            payload["statements"]["cash_flow_statement"][
                "operating_activities"
            ]["net_cash_from_operating_activities"],
            Decimal("38000"),
        )
        self.assertEqual(payload["ledger"]["Cash"], Decimal("128000"))
        self.assertEqual(
            payload["statements"]["balance_sheet"]["total_assets"],
            Decimal("173000"),
        )
        self.assertTrue(
            all(
                check["pass"]
                for check in payload["reconciliations"].values()
            )
        )

    def test_failed_formula_reports_difference(self):
        altered_statements = copy.deepcopy(self.payload["statements"])
        altered_statements["balance_sheet"]["total_assets"] += Decimal("1")

        reconciliations = starter.build_reconciliations(
            self.payload["transactions"],
            altered_statements,
        )
        failed_check = reconciliations[
            "assets_equal_liabilities_and_equity"
        ]

        self.assertFalse(failed_check["pass"])
        self.assertEqual(failed_check["difference"], Decimal("1"))


if __name__ == "__main__":
    unittest.main()
