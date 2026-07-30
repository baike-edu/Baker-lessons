#!/usr/bin/env python3
"""Normalize supported note lines into a consistent transaction schema."""

import argparse
import json
import math
import re
from decimal import Decimal, InvalidOperation
from pathlib import Path


DATE_PATTERN = re.compile(
    r"^\s*(?:"
    r"\d{4}-\d{1,2}-\d{1,2}"
    r"|\d{4}/\d{1,2}/\d{1,2}"
    r"|\d{4}\.\d{1,2}\.\d{1,2}"
    r"|\d{4}年\d{1,2}月\d{1,2}日"
    r")(?=\s|[,，:：]|$)[\s,，:：]*"
)
AMOUNT_TOKEN = r"(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?"
AMOUNT_PATTERN = re.compile(
    rf"(?<![\d,.])(?P<amount>{AMOUNT_TOKEN})(?!\d|[,.]\d)"
)
TOTAL_LABEL_PATTERN = (
    r"(?:收入总额|总收入|服务收入|收入|total(?:\s+revenue)?|revenue)"
)
CASH_LABEL_PATTERN = r"(?:收到现金|现金|cash)"
AR_LABEL_PATTERN = (
    r"(?:应收账款|应收|a\s*/\s*r|accounts?\s+receivable|receivable)"
)
SUPPORTED_TYPES = {
    "owner_investment",
    "equipment_purchase_cash",
    "revenue_mixed",
    "depreciation",
    "debt_borrowing",
    "interest_paid",
}

CHART_OF_ACCOUNTS = {
    "Cash": "asset",
    "Accounts Receivable": "asset",
    "PPE": "asset",
    "Debt": "liability",
    "Contributed Capital": "equity",
    "Retained Earnings": "equity",
    "Revenue": "revenue",
    "Depreciation Expense": "expense",
    "Interest Expense": "expense",
    "Accumulated Depreciation": "contra_asset",
}

DEBIT_NORMAL_ACCOUNT_TYPES = {"asset", "expense"}
TEMPORARY_ACCOUNT_TYPES = {"revenue", "expense"}

# Each rule is (journal side, approved account, normalized amount field).
TRANSACTION_POSTING_RULES = {
    "owner_investment": (
        ("debits", "Cash", "total"),
        ("credits", "Contributed Capital", "total"),
    ),
    "equipment_purchase_cash": (
        ("debits", "PPE", "total"),
        ("credits", "Cash", "total"),
    ),
    "revenue_mixed": (
        ("debits", "Cash", "cash"),
        ("debits", "Accounts Receivable", "accounts_receivable"),
        ("credits", "Revenue", "total"),
    ),
    "depreciation": (
        ("debits", "Depreciation Expense", "total"),
        ("credits", "Accumulated Depreciation", "total"),
    ),
    "debt_borrowing": (
        ("debits", "Cash", "total"),
        ("credits", "Debt", "total"),
    ),
    "interest_paid": (
        ("debits", "Interest Expense", "total"),
        ("credits", "Cash", "total"),
    ),
}


def remove_date(text):
    """Strip one leading date prefix without changing dates elsewhere."""
    return DATE_PATTERN.sub("", text, count=1).strip()


def _to_number(amount_text):
    """Convert a matched amount to the numeric representation used by the schema."""
    return float(amount_text.replace(",", ""))


def _amount_for_label(text, label_pattern):
    label_match = re.search(label_pattern, text, re.IGNORECASE)
    if label_match is None:
        return None

    label_start = label_match.start()
    label_end = label_match.end()
    best_amount = None
    best_distance = None
    best_is_after_label = None

    for match in AMOUNT_PATTERN.finditer(text):
        amount_start = match.start()
        amount_end = match.end()
        if amount_end <= label_start:
            distance = label_start - amount_end
            is_after_label = False
        elif amount_start >= label_end:
            distance = amount_start - label_end
            is_after_label = True
        else:
            continue

        amount_value = _to_number(match.group("amount"))
        if best_amount is None:
            best_amount = amount_value
            best_distance = distance
            best_is_after_label = is_after_label
            continue

        if distance < best_distance or (
            distance == best_distance and is_after_label and not best_is_after_label
        ):
            best_amount = amount_value
            best_distance = distance
            best_is_after_label = is_after_label

    return best_amount


def extract_amounts(text):
    """Extract named monetary amounts, excluding a leading transaction date."""
    cleaned_text = remove_date(text)
    numeric_amounts = [
        _to_number(match.group("amount"))
        for match in AMOUNT_PATTERN.finditer(cleaned_text)
    ]
    if not numeric_amounts:
        return {}

    if classify_transaction(cleaned_text) != "revenue_mixed":
        return {"total": numeric_amounts[0]}

    amounts = {
        "total": _amount_for_label(cleaned_text, TOTAL_LABEL_PATTERN)
        or numeric_amounts[0]
    }
    cash = _amount_for_label(cleaned_text, CASH_LABEL_PATTERN)
    accounts_receivable = _amount_for_label(cleaned_text, AR_LABEL_PATTERN)

    if cash is not None:
        amounts["cash"] = cash
    if accounts_receivable is not None:
        amounts["accounts_receivable"] = accounts_receivable
    return amounts


def classify_transaction(text):
    """Classify a note line into one of the supported transaction types."""
    normalized = text.lower()
    if "创始人投入现金" in text or "投入现金" in text or "invested" in normalized:
        return "owner_investment"
    if "设备" in text or "equipment" in normalized:
        return "equipment_purchase_cash"
    if "收入" in text or "revenue" in normalized:
        return "revenue_mixed"
    if "折旧" in text or "depreciation" in normalized:
        return "depreciation"
    if "借款" in text or "borrow" in normalized:
        return "debt_borrowing"
    if "利息" in text or "interest" in normalized:
        return "interest_paid"
    return None


def _as_decimal(value):
    """Return a finite Decimal for validation, or None for invalid input."""
    if isinstance(value, bool):
        return None
    try:
        decimal_value = Decimal(str(value))
    except (InvalidOperation, TypeError, ValueError):
        return None
    if not decimal_value.is_finite():
        return None
    if isinstance(value, float) and not math.isfinite(value):
        return None
    return decimal_value


def _validation_error(transaction):
    transaction_type = transaction.get("type")
    if transaction_type not in SUPPORTED_TYPES:
        return "unsupported_transaction_type"

    amounts = transaction.get("amounts")
    if not isinstance(amounts, dict) or "total" not in amounts:
        return "missing_total_amount"

    decimal_amounts = {}
    for name, value in amounts.items():
        decimal_value = _as_decimal(value)
        if decimal_value is None or decimal_value < 0:
            return "invalid_amount"
        decimal_amounts[name] = decimal_value

    if decimal_amounts["total"] <= 0:
        return "invalid_amount"

    if transaction_type == "revenue_mixed":
        required_parts = {"cash", "accounts_receivable"}
        if not required_parts.issubset(decimal_amounts):
            return "missing_revenue_breakdown"
        if (
            decimal_amounts["cash"]
            + decimal_amounts["accounts_receivable"]
            != decimal_amounts["total"]
        ):
            return "inconsistent_revenue_amounts"

    return None


def validate_transaction(transaction):
    """Return whether a normalized transaction is complete and consistent."""
    return _validation_error(transaction) is None


def create_journal_entry(transaction):
    """Create debit and credit postings from fixed, approved account rules."""
    if not validate_transaction(transaction):
        raise ValueError("cannot post an invalid transaction")

    transaction_type = transaction["type"]
    rules = TRANSACTION_POSTING_RULES.get(transaction_type)
    if rules is None:
        raise ValueError(f"no posting rule for {transaction_type}")

    journal_entry = {"debits": [], "credits": []}
    for side, account, amount_field in rules:
        if account not in CHART_OF_ACCOUNTS:
            raise ValueError(f"unapproved account: {account}")

        amount = transaction["amounts"].get(amount_field)
        decimal_amount = _as_decimal(amount)
        if decimal_amount is None or decimal_amount < 0:
            raise ValueError(f"invalid posting amount: {amount_field}")
        if decimal_amount == 0:
            continue

        journal_entry[side].append(
            {
                "account": account,
                "amount": amount,
            }
        )

    return journal_entry


def _journal_entry_error(journal_entry):
    if not isinstance(journal_entry, dict):
        return "invalid_journal_entry"

    totals = {}
    for side in ("debits", "credits"):
        postings = journal_entry.get(side)
        if not isinstance(postings, list) or not postings:
            return f"missing_{side}"

        side_total = Decimal("0")
        for posting in postings:
            if not isinstance(posting, dict):
                return "invalid_posting"
            if posting.get("account") not in CHART_OF_ACCOUNTS:
                return "unapproved_account"

            amount = _as_decimal(posting.get("amount"))
            if amount is None or amount <= 0:
                return "invalid_posting_amount"
            side_total += amount

        totals[side] = side_total

    if totals["debits"] != totals["credits"]:
        return "unbalanced_journal_entry"
    return None


def validate_journal_entry(journal_entry):
    """Return whether postings use approved accounts and balance exactly."""
    return _journal_entry_error(journal_entry) is None


def create_ledger():
    """Return an empty ledger whose balances use each account's normal side."""
    return {account: Decimal("0") for account in CHART_OF_ACCOUNTS}


def apply_posting(ledger, side, posting):
    """Apply one debit or credit to a normal-balance ledger in place."""
    if side not in ("debits", "credits"):
        raise ValueError(f"invalid posting side: {side}")
    if not isinstance(posting, dict):
        raise ValueError("invalid posting")

    account = posting.get("account")
    if account not in CHART_OF_ACCOUNTS or account not in ledger:
        raise ValueError(f"unapproved account: {account}")

    amount = _as_decimal(posting.get("amount"))
    if amount is None or amount <= 0:
        raise ValueError("invalid posting amount")

    account_type = CHART_OF_ACCOUNTS[account]
    debit_increases = account_type in DEBIT_NORMAL_ACCOUNT_TYPES
    posting_increases = (side == "debits") == debit_increases
    ledger[account] += amount if posting_increases else -amount


def apply_journal_entry(ledger, journal_entry):
    """Validate and apply one complete double-entry journal entry."""
    journal_error = _journal_entry_error(journal_entry)
    if journal_error is not None:
        raise ValueError(journal_error)

    for side in ("debits", "credits"):
        for posting in journal_entry[side]:
            apply_posting(ledger, side, posting)


def close_temporary_accounts(ledger):
    """Close revenue and expenses into Retained Earnings in place."""
    for account, account_type in CHART_OF_ACCOUNTS.items():
        if account_type not in TEMPORARY_ACCOUNT_TYPES:
            continue

        balance = ledger[account]
        ledger["Retained Earnings"] += (
            balance if account_type == "revenue" else -balance
        )
        ledger[account] = Decimal("0")


def calculate_account_balances(transactions, close_accounts=True):
    """Post every transaction and return exact Decimal account balances."""
    entries = []
    for transaction in transactions:
        if not isinstance(transaction, dict):
            raise ValueError("invalid transaction")
        journal_entry = transaction.get("journal_entry")
        journal_error = _journal_entry_error(journal_entry)
        if journal_error is not None:
            raise ValueError(journal_error)
        entries.append(journal_entry)

    ledger = create_ledger()
    for journal_entry in entries:
        apply_journal_entry(ledger, journal_entry)

    if close_accounts:
        close_temporary_accounts(ledger)
    return ledger


def net_ppe_balance(ledger):
    """Return PPE net of its accumulated depreciation contra-account."""
    return ledger["PPE"] - ledger["Accumulated Depreciation"]


def build_income_statement(preclosing_ledger):
    """Build an Income Statement from unclosed revenue and expense balances."""
    revenue = preclosing_ledger["Revenue"]
    depreciation_expense = preclosing_ledger["Depreciation Expense"]
    interest_expense = preclosing_ledger["Interest Expense"]
    total_expenses = depreciation_expense + interest_expense
    return {
        "revenue": revenue,
        "depreciation_expense": depreciation_expense,
        "interest_expense": interest_expense,
        "total_expenses": total_expenses,
        "net_income": revenue - total_expenses,
    }


def build_balance_sheet(closed_ledger):
    """Build a Balance Sheet from permanent, post-closing balances."""
    net_ppe = net_ppe_balance(closed_ledger)
    total_assets = (
        closed_ledger["Cash"]
        + closed_ledger["Accounts Receivable"]
        + net_ppe
    )
    total_liabilities = closed_ledger["Debt"]
    total_equity = (
        closed_ledger["Contributed Capital"]
        + closed_ledger["Retained Earnings"]
    )
    return {
        "assets": {
            "cash": closed_ledger["Cash"],
            "accounts_receivable": closed_ledger["Accounts Receivable"],
            "ppe": closed_ledger["PPE"],
            "accumulated_depreciation": closed_ledger[
                "Accumulated Depreciation"
            ],
            "net_ppe": net_ppe,
        },
        "total_assets": total_assets,
        "liabilities": {
            "debt": closed_ledger["Debt"],
        },
        "total_liabilities": total_liabilities,
        "equity": {
            "contributed_capital": closed_ledger["Contributed Capital"],
            "retained_earnings": closed_ledger["Retained Earnings"],
        },
        "total_equity": total_equity,
        "total_liabilities_and_equity": total_liabilities + total_equity,
    }


def _cash_effect(journal_entry):
    """Return the exact signed change in Cash caused by one journal entry."""
    cash_change = Decimal("0")
    for posting in journal_entry["debits"]:
        if posting["account"] == "Cash":
            cash_change += _as_decimal(posting["amount"])
    for posting in journal_entry["credits"]:
        if posting["account"] == "Cash":
            cash_change -= _as_decimal(posting["amount"])
    return cash_change


def build_cash_flow_statement(transactions, ending_cash):
    """Classify every supported transaction's cash effect by activity."""
    cash_flows = {
        "customer_collections": Decimal("0"),
        "interest_paid": Decimal("0"),
        "equipment_purchase": Decimal("0"),
        "owner_investment": Decimal("0"),
        "debt_borrowing": Decimal("0"),
    }
    line_item_for_type = {
        "revenue_mixed": "customer_collections",
        "interest_paid": "interest_paid",
        "equipment_purchase_cash": "equipment_purchase",
        "owner_investment": "owner_investment",
        "debt_borrowing": "debt_borrowing",
    }

    for transaction in transactions:
        line_item = line_item_for_type.get(transaction["type"])
        cash_change = _cash_effect(transaction["journal_entry"])
        if line_item is None:
            if cash_change != 0:
                raise ValueError(
                    f"unclassified cash movement: {transaction['type']}"
                )
            continue
        cash_flows[line_item] += cash_change

    net_operating = (
        cash_flows["customer_collections"] + cash_flows["interest_paid"]
    )
    net_investing = cash_flows["equipment_purchase"]
    net_financing = (
        cash_flows["owner_investment"] + cash_flows["debt_borrowing"]
    )
    net_change = net_operating + net_investing + net_financing
    beginning_cash = ending_cash - net_change

    return {
        "operating_activities": {
            "customer_collections": cash_flows["customer_collections"],
            "interest_paid": cash_flows["interest_paid"],
            "net_cash_from_operating_activities": net_operating,
        },
        "investing_activities": {
            "equipment_purchase": cash_flows["equipment_purchase"],
            "net_cash_from_investing_activities": net_investing,
        },
        "financing_activities": {
            "owner_investment": cash_flows["owner_investment"],
            "debt_borrowing": cash_flows["debt_borrowing"],
            "net_cash_from_financing_activities": net_financing,
        },
        "beginning_cash": beginning_cash,
        "net_change_in_cash": net_change,
        "ending_cash": ending_cash,
    }


def build_financial_statements(transactions, closed_ledger):
    """Build three linked financial statements from posted transactions."""
    preclosing_ledger = calculate_account_balances(
        transactions, close_accounts=False
    )
    return {
        "income_statement": build_income_statement(preclosing_ledger),
        "balance_sheet": build_balance_sheet(closed_ledger),
        "cash_flow_statement": build_cash_flow_statement(
            transactions, closed_ledger["Cash"]
        ),
    }


def _formula_check(left_value, right_value, supporting_numbers):
    """Return a consistent reconciliation result for a two-sided formula."""
    difference = left_value - right_value
    return {
        "pass": difference == 0,
        "difference": difference,
        "supporting_numbers": supporting_numbers,
    }


def reconcile_journal_entries(transactions):
    """Prove that debits equal credits for every posted transaction."""
    transaction_checks = []
    total_debits = Decimal("0")
    total_credits = Decimal("0")
    total_absolute_difference = Decimal("0")

    for transaction in transactions:
        journal_entry = transaction["journal_entry"]
        debit_total = sum(
            (
                _as_decimal(posting["amount"])
                for posting in journal_entry["debits"]
            ),
            Decimal("0"),
        )
        credit_total = sum(
            (
                _as_decimal(posting["amount"])
                for posting in journal_entry["credits"]
            ),
            Decimal("0"),
        )
        difference = debit_total - credit_total
        transaction_checks.append(
            {
                "transaction_id": transaction["id"],
                "pass": difference == 0,
                "difference": difference,
                "debits": debit_total,
                "credits": credit_total,
            }
        )
        total_debits += debit_total
        total_credits += credit_total
        total_absolute_difference += abs(difference)

    return {
        "pass": all(check["pass"] for check in transaction_checks),
        "difference": total_absolute_difference,
        "supporting_numbers": {
            "total_debits": total_debits,
            "total_credits": total_credits,
            "transaction_checks": transaction_checks,
        },
    }


def build_reconciliations(transactions, statements):
    """Run the accounting equation, cash, indirect CFO, and journal checks."""
    income_statement = statements["income_statement"]
    balance_sheet = statements["balance_sheet"]
    cash_flow_statement = statements["cash_flow_statement"]

    total_assets = balance_sheet["total_assets"]
    total_liabilities_and_equity = balance_sheet[
        "total_liabilities_and_equity"
    ]
    balance_sheet_check = _formula_check(
        total_assets,
        total_liabilities_and_equity,
        {
            "total_assets": total_assets,
            "total_liabilities": balance_sheet["total_liabilities"],
            "total_equity": balance_sheet["total_equity"],
            "total_liabilities_and_equity": total_liabilities_and_equity,
        },
    )

    beginning_cash = cash_flow_statement["beginning_cash"]
    operating_cash_flow = cash_flow_statement["operating_activities"][
        "net_cash_from_operating_activities"
    ]
    investing_cash_flow = cash_flow_statement["investing_activities"][
        "net_cash_from_investing_activities"
    ]
    financing_cash_flow = cash_flow_statement["financing_activities"][
        "net_cash_from_financing_activities"
    ]
    ending_cash = cash_flow_statement["ending_cash"]
    expected_ending_cash = (
        beginning_cash
        + operating_cash_flow
        + investing_cash_flow
        + financing_cash_flow
    )
    cash_check = _formula_check(
        ending_cash,
        expected_ending_cash,
        {
            "ending_cash": ending_cash,
            "beginning_cash": beginning_cash,
            "operating_cash_flow": operating_cash_flow,
            "investing_cash_flow": investing_cash_flow,
            "financing_cash_flow": financing_cash_flow,
            "expected_ending_cash": expected_ending_cash,
        },
    )

    beginning_accounts_receivable = Decimal("0")
    ending_accounts_receivable = balance_sheet["assets"][
        "accounts_receivable"
    ]
    increase_in_accounts_receivable = (
        ending_accounts_receivable - beginning_accounts_receivable
    )
    net_income = income_statement["net_income"]
    depreciation = income_statement["depreciation_expense"]
    expected_operating_cash_flow = (
        net_income + depreciation - increase_in_accounts_receivable
    )
    operating_cash_flow_check = _formula_check(
        operating_cash_flow,
        expected_operating_cash_flow,
        {
            "operating_cash_flow": operating_cash_flow,
            "net_income": net_income,
            "depreciation": depreciation,
            "beginning_accounts_receivable": beginning_accounts_receivable,
            "ending_accounts_receivable": ending_accounts_receivable,
            "increase_in_accounts_receivable": increase_in_accounts_receivable,
            "expected_operating_cash_flow": expected_operating_cash_flow,
        },
    )

    return {
        "assets_equal_liabilities_and_equity": balance_sheet_check,
        "ending_cash_reconciliation": cash_check,
        "operating_cash_flow_reconciliation": operating_cash_flow_check,
        "journal_entries_balanced": reconcile_journal_entries(transactions),
    }


def _json_decimal(value):
    """Convert exact internal amounts only at the JSON output boundary."""
    if isinstance(value, Decimal):
        return int(value) if value == value.to_integral_value() else float(value)
    raise TypeError(f"Object of type {type(value).__name__} is not JSON serializable")


def _empty_statements():
    return {
        "income_statement": {},
        "balance_sheet": {},
        "cash_flow_statement": {},
    }


def build_incomplete_payload(lines):
    transactions = []
    unparsed_lines = []
    journal_entry_errors = []

    for line_number, raw_line in enumerate(lines, start=1):
        text = raw_line.strip()
        if not text or text.startswith("#"):
            continue

        transaction_type = classify_transaction(text)
        amounts = extract_amounts(text)

        if transaction_type is None:
            unparsed_lines.append(
                {
                    "source_line": line_number,
                    "source_text": raw_line,
                    "reason": "unrecognized_transaction_type",
                }
            )
            continue

        transaction = {
            "id": f"TX-{len(transactions) + 1:03d}",
            "source_line": line_number,
            "source_text": raw_line,
            "type": transaction_type,
            "amounts": amounts,
            "confidence": 1.0,
            "requires_review": False,
        }
        validation_error = _validation_error(transaction)
        if validation_error is not None:
            unparsed_lines.append(
                {
                    "source_line": line_number,
                    "source_text": raw_line,
                    "reason": validation_error,
                }
            )
            continue

        try:
            journal_entry = create_journal_entry(transaction)
            journal_error = _journal_entry_error(journal_entry)
        except (KeyError, TypeError, ValueError) as error:
            journal_entry = None
            journal_error = str(error)

        if journal_error is not None:
            transaction["requires_review"] = True
            transaction["review_reason"] = journal_error
            journal_entry_errors.append(transaction["id"])
        else:
            transaction["journal_entry"] = journal_entry

        transactions.append(transaction)

    ready_for_statements = not unparsed_lines and not journal_entry_errors
    ledger = calculate_account_balances(transactions) if ready_for_statements else {}
    statements = (
        build_financial_statements(transactions, ledger)
        if ready_for_statements
        else _empty_statements()
    )
    reconciliations = (
        build_reconciliations(transactions, statements)
        if ready_for_statements
        else {}
    )
    reconciliations_pass = all(
        check["pass"] for check in reconciliations.values()
    )
    payload_ready = ready_for_statements and reconciliations_pass
    return {
        "schema_version": "1.0",
        "status": "ready" if payload_ready else "review_required",
        "transactions": transactions,
        "unparsed_lines": unparsed_lines,
        "ledger": ledger,
        "statements": statements,
        "reconciliations": reconciliations,
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("input", type=Path)
    args = parser.parse_args()
    lines = args.input.read_text(encoding="utf-8").splitlines()
    print(
        json.dumps(
            build_incomplete_payload(lines),
            ensure_ascii=False,
            indent=2,
            default=_json_decimal,
        )
    )


if __name__ == "__main__":
    main()
