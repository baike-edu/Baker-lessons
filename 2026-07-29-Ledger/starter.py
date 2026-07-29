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


def build_incomplete_payload(lines):
    transactions = []
    unparsed_lines = []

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

        transactions.append(transaction)

    return {
        "schema_version": "1.0",
        "status": "review_required" if unparsed_lines else "ready",
        "transactions": transactions,
        "unparsed_lines": unparsed_lines,
        "statements": {
            "income_statement": {},
            "balance_sheet": {},
            "cash_flow_statement": {},
        },
        "reconciliations": {},
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("input", type=Path)
    args = parser.parse_args()
    lines = args.input.read_text(encoding="utf-8").splitlines()
    print(json.dumps(build_incomplete_payload(lines), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
