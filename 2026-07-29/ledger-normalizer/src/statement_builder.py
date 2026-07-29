#!/usr/bin/env python3
"""Convert informal English/Chinese transaction notes into linked statements."""

from __future__ import annotations

import argparse
import json
import re
from dataclasses import dataclass, field
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Iterable


ZERO = Decimal("0")
ASSET_ACCOUNTS = {"cash", "accounts_receivable", "inventory", "ppe"}
CONTRA_ASSET_ACCOUNTS = {"accumulated_depreciation"}
LIABILITY_ACCOUNTS = {"accounts_payable", "debt"}
EQUITY_ACCOUNTS = {"contributed_capital"}
REVENUE_ACCOUNTS = {"revenue"}
EXPENSE_ACCOUNTS = {"operating_expense", "depreciation_expense", "interest_expense"}
DIVIDEND_ACCOUNTS = {"dividends"}
ALL_ACCOUNTS = (
    ASSET_ACCOUNTS
    | CONTRA_ASSET_ACCOUNTS
    | LIABILITY_ACCOUNTS
    | EQUITY_ACCOUNTS
    | REVENUE_ACCOUNTS
    | EXPENSE_ACCOUNTS
    | DIVIDEND_ACCOUNTS
)


def number(value: Decimal):
    """Return an int when exact, otherwise a JSON-compatible float."""
    if value == value.to_integral_value():
        return int(value)
    return float(value)


def posting(account: str, debit: Decimal = ZERO, credit: Decimal = ZERO) -> dict:
    return {"account": account, "debit": debit, "credit": credit}


@dataclass
class Transaction:
    source_line: int
    source_text: str
    kind: str
    postings: list[dict]
    cash_category: str | None = None
    cash_amount: Decimal = ZERO
    confidence: Decimal = Decimal("0.95")
    notes: list[str] = field(default_factory=list)

    def to_dict(self, transaction_id: str) -> dict:
        return {
            "id": transaction_id,
            "source_line": self.source_line,
            "source_text": self.source_text,
            "type": self.kind,
            "confidence": number(self.confidence),
            "postings": [
                {
                    "account": item["account"],
                    "debit": number(item["debit"]),
                    "credit": number(item["credit"]),
                }
                for item in self.postings
            ],
            "cash_flow": (
                {"category": self.cash_category, "amount": number(self.cash_amount)}
                if self.cash_category
                else None
            ),
            "notes": self.notes,
        }


class NoteParser:
    """Transparent bilingual rules for common early-stage transactions."""

    DATE_PREFIX = re.compile(
        r"^\s*(?:\d{4}[-/]\d{1,2}[-/]\d{1,2}|\d{1,2}[-/]\d{1,2})\s*[:：-]?\s*"
    )
    BULLET_PREFIX = re.compile(r"^\s*(?:[-*•]|\d+[.)、])\s*")
    AMOUNT = re.compile(r"(?<![\w])(?:USD|RMB|CNY|[$¥￥])?\s*(-?\d[\d,]*(?:\.\d+)?)", re.I)

    def clean(self, line: str) -> str:
        value = self.BULLET_PREFIX.sub("", line.strip())
        return self.DATE_PREFIX.sub("", value).strip()

    def amounts(self, text: str) -> list[Decimal]:
        result = []
        for raw in self.AMOUNT.findall(text):
            try:
                result.append(Decimal(raw.replace(",", "")))
            except InvalidOperation:
                continue
        return result

    @staticmethod
    def has(text: str, *patterns: str) -> bool:
        lower = text.lower()
        return any(pattern in lower for pattern in patterns)

    def parse(self, line_no: int, raw_line: str) -> Transaction | None:
        text = self.clean(raw_line)
        if not text or text.startswith("#"):
            return None
        amounts = self.amounts(text)
        if not amounts:
            raise ValueError("No amount found")

        if self.has(text, "invested", "capital contribution", "owner contribution", "投入现金", "投入资本", "注资"):
            amount = amounts[0]
            return Transaction(line_no, text, "owner_investment", [posting("cash", debit=amount), posting("contributed_capital", credit=amount)], "financing", amount)

        if self.has(text, "borrowed", "loan proceeds", "bank loan", "银行借款", "借入"):
            amount = amounts[0]
            return Transaction(line_no, text, "debt_borrowing", [posting("cash", debit=amount), posting("debt", credit=amount)], "financing", amount)

        if self.has(text, "depreciation", "折旧"):
            amount = amounts[0]
            return Transaction(line_no, text, "depreciation", [posting("depreciation_expense", debit=amount), posting("accumulated_depreciation", credit=amount)], confidence=Decimal("0.99"))

        if self.has(text, "dividend", "distribution to owner", "股利", "分红"):
            amount = amounts[0]
            return Transaction(line_no, text, "dividend", [posting("dividends", debit=amount), posting("cash", credit=amount)], "financing", -amount)

        is_equipment = self.has(text, "equipment", "ppe", "fixed asset", "设备", "固定资产")
        is_purchase = self.has(text, "bought", "purchased", "buy", "paid", "购买", "购入", "支付")
        if is_equipment and is_purchase:
            amount = amounts[0]
            return Transaction(line_no, text, "equipment_purchase_cash", [posting("ppe", debit=amount), posting("cash", credit=amount)], "investing", -amount, Decimal("0.97"))

        is_inventory = self.has(text, "inventory", "stock for resale", "库存", "存货")
        if is_inventory and is_purchase:
            amount = amounts[0]
            if self.has(text, "on credit", "payable", "赊购", "应付"):
                return Transaction(line_no, text, "inventory_purchase_credit", [posting("inventory", debit=amount), posting("accounts_payable", credit=amount)], confidence=Decimal("0.95"))
            return Transaction(line_no, text, "inventory_purchase_cash", [posting("inventory", debit=amount), posting("cash", credit=amount)], "operating", -amount, Decimal("0.94"))

        if self.has(text, "collected receivable", "collected accounts receivable", "received from customer balance", "收回应收", "收到客户欠款"):
            amount = amounts[0]
            return Transaction(line_no, text, "accounts_receivable_collection", [posting("cash", debit=amount), posting("accounts_receivable", credit=amount)], "operating", amount)

        if self.has(text, "paid payable", "paid supplier balance", "settled payable", "支付应付", "偿还应付"):
            amount = amounts[0]
            return Transaction(line_no, text, "accounts_payable_payment", [posting("accounts_payable", debit=amount), posting("cash", credit=amount)], "operating", -amount)

        if self.has(text, "revenue", "sales", "service income", "收入", "销售"):
            total = amounts[0]
            mentions_cash = self.has(text, "cash", "collected", "received", "现金", "收到")
            mentions_ar = self.has(text, "receivable", "on credit", "应收", "赊销")
            cash = total
            receivable = ZERO
            notes: list[str] = []
            if mentions_cash and mentions_ar:
                if len(amounts) < 2:
                    raise ValueError("Mixed cash/A/R revenue needs total and cash amount")
                cash = amounts[1]
                receivable = total - cash
                if len(amounts) >= 3 and amounts[2] != receivable:
                    raise ValueError("Revenue does not equal cash plus accounts receivable")
            elif mentions_ar and not mentions_cash:
                cash, receivable = ZERO, total
            elif not mentions_cash:
                notes.append("No payment wording found; treated as cash revenue")
            entries = []
            if cash:
                entries.append(posting("cash", debit=cash))
            if receivable:
                entries.append(posting("accounts_receivable", debit=receivable))
            entries.append(posting("revenue", credit=total))
            kind = "revenue_mixed" if cash and receivable else ("revenue_credit" if receivable else "revenue_cash")
            return Transaction(line_no, text, kind, entries, "operating" if cash else None, cash, Decimal("0.98"), notes)

        if self.has(text, "interest", "利息") and self.has(text, "paid", "payment", "cash", "支付", "现金"):
            amount = amounts[0]
            return Transaction(line_no, text, "interest_paid", [posting("interest_expense", debit=amount), posting("cash", credit=amount)], "operating", -amount, Decimal("0.98"))

        expense_labels = {
            "salary": ("salary", "wage", "payroll", "工资", "薪酬"),
            "rent": ("rent", "租金", "房租"),
            "utilities": ("utilities", "electricity", "water bill", "水电", "电费"),
            "marketing": ("marketing", "advertising", "广告", "营销"),
            "other": ("operating expense", "expense", "费用"),
        }
        for label, keywords in expense_labels.items():
            if self.has(text, *keywords) and self.has(text, "paid", "cash", "payment", "支付", "现金"):
                amount = amounts[0]
                return Transaction(line_no, text, "operating_expense_cash", [posting("operating_expense", debit=amount), posting("cash", credit=amount)], "operating", -amount, Decimal("0.93"), [f"expense_label={label}"])

        raise ValueError("Unsupported or ambiguous wording")


def account_balances(transactions: Iterable[Transaction]) -> dict[str, Decimal]:
    balances = {account: ZERO for account in ALL_ACCOUNTS}
    credit_normal = LIABILITY_ACCOUNTS | EQUITY_ACCOUNTS | REVENUE_ACCOUNTS | CONTRA_ASSET_ACCOUNTS
    for transaction in transactions:
        for item in transaction.postings:
            movement = item["credit"] - item["debit"] if item["account"] in credit_normal else item["debit"] - item["credit"]
            balances[item["account"]] += movement
    return balances


def build_payload(
    lines: Iterable[str], company: str | None = None, period: str | None = None, currency: str = "USD"
) -> dict:
    parser = NoteParser()
    transactions: list[Transaction] = []
    unparsed = []
    for line_no, raw in enumerate(lines, start=1):
        try:
            result = parser.parse(line_no, raw)
            if result:
                transactions.append(result)
        except ValueError as exc:
            clean = parser.clean(raw)
            if clean and not clean.startswith("#"):
                unparsed.append({"source_line": line_no, "source_text": clean, "reason": str(exc)})

    balances = account_balances(transactions)
    revenue = balances["revenue"]
    operating_expense = balances["operating_expense"]
    depreciation = balances["depreciation_expense"]
    interest = balances["interest_expense"]
    operating_income = revenue - operating_expense - depreciation
    net_income = operating_income - interest

    cash = balances["cash"]
    ar = balances["accounts_receivable"]
    inventory = balances["inventory"]
    gross_ppe = balances["ppe"]
    accumulated_depreciation = balances["accumulated_depreciation"]
    net_ppe = gross_ppe - accumulated_depreciation
    total_assets = cash + ar + inventory + net_ppe
    ap = balances["accounts_payable"]
    debt = balances["debt"]
    total_liabilities = ap + debt
    contributed_capital = balances["contributed_capital"]
    dividends = balances["dividends"]
    retained_earnings = net_income - dividends
    total_equity = contributed_capital + retained_earnings
    total_le = total_liabilities + total_equity

    cash_flows = {"operating": ZERO, "investing": ZERO, "financing": ZERO}
    for transaction in transactions:
        if transaction.cash_category:
            cash_flows[transaction.cash_category] += transaction.cash_amount
    net_cash_change = sum(cash_flows.values(), ZERO)
    indirect_cfo = net_income + depreciation - ar - inventory + ap

    journal_pass = all(
        sum((item["debit"] for item in transaction.postings), ZERO)
        == sum((item["credit"] for item in transaction.postings), ZERO)
        for transaction in transactions
    )
    bs_difference = total_assets - total_le
    cash_difference = cash - net_cash_change
    cfo_difference = indirect_cfo - cash_flows["operating"]

    warnings = []
    for account, value in (("cash", cash), ("accounts_receivable", ar), ("inventory", inventory), ("net_ppe", net_ppe), ("accounts_payable", ap), ("debt", debt)):
        if value < 0:
            warnings.append(f"Unexpected negative balance: {account}={number(value)}")

    statement_data = {
        "income_statement": {
            "revenue": number(revenue),
            "operating_expenses": number(-operating_expense),
            "depreciation_expense": number(-depreciation),
            "operating_income": number(operating_income),
            "interest_expense": number(-interest),
            "net_income": number(net_income),
        },
        "balance_sheet": {
            "assets": {
                "cash": number(cash),
                "accounts_receivable": number(ar),
                "inventory": number(inventory),
                "gross_ppe": number(gross_ppe),
                "accumulated_depreciation": number(-accumulated_depreciation),
                "net_ppe": number(net_ppe),
                "total_assets": number(total_assets),
            },
            "liabilities": {"accounts_payable": number(ap), "debt": number(debt), "total_liabilities": number(total_liabilities)},
            "equity": {
                "contributed_capital": number(contributed_capital),
                "retained_earnings": number(retained_earnings),
                "total_equity": number(total_equity),
            },
            "total_liabilities_and_equity": number(total_le),
        },
        "cash_flow_statement": {
            "cash_flow_from_operations": number(cash_flows["operating"]),
            "cash_flow_from_investing": number(cash_flows["investing"]),
            "cash_flow_from_financing": number(cash_flows["financing"]),
            "net_change_in_cash": number(net_cash_change),
            "beginning_cash": 0,
            "ending_cash": number(cash),
        },
    }

    reconciliation_data = {
        "journal_entries_balance": {"pass": journal_pass},
        "balance_sheet_balances": {"pass": bs_difference == 0, "difference": number(bs_difference)},
        "cash_reconciles": {"pass": cash_difference == 0, "difference": number(cash_difference)},
        "indirect_cfo_reconciles": {
            "pass": cfo_difference == 0,
            "calculated_cfo": number(indirect_cfo),
            "reported_cfo": number(cash_flows["operating"]),
            "difference": number(cfo_difference),
        },
    }
    all_checks_pass = all(item["pass"] for item in reconciliation_data.values())

    return {
        "schema_version": "1.0",
        "company": company,
        "period": period,
        "currency": currency,
        "status": "ready" if all_checks_pass and not unparsed and not warnings else "review_required",
        "assumptions": ["opening_balances_zero", "single_currency", "taxes_ignored"],
        "transactions": [transaction.to_dict(f"TX-{index:03d}") for index, transaction in enumerate(transactions, start=1)],
        "unparsed_lines": unparsed,
        "statements": statement_data,
        "reconciliations": reconciliation_data,
        "warnings": warnings,
    }


def main() -> None:
    cli = argparse.ArgumentParser(description="Convert informal transaction notes into linked financial statements.")
    cli.add_argument("input", type=Path, help="UTF-8 text file with one transaction per line")
    cli.add_argument("--output", type=Path, help="Write JSON to this path; defaults to stdout")
    cli.add_argument("--company", help="Company name included in the JSON payload")
    cli.add_argument("--period", help="Reporting period included in the JSON payload")
    cli.add_argument("--currency", default="USD", help="Currency code (default: USD)")
    args = cli.parse_args()

    payload = build_payload(args.input.read_text(encoding="utf-8").splitlines(), args.company, args.period, args.currency)
    rendered = json.dumps(payload, ensure_ascii=False, indent=2) + "\n"
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(rendered, encoding="utf-8")
        print(f"Wrote {args.output} ({payload['status']})")
    else:
        print(rendered, end="")


if __name__ == "__main__":
    main()

