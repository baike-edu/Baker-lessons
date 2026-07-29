#!/usr/bin/env python3
"""Stage 1 starter: normalize supported note lines into a consistent transaction schema."""

import argparse
import json
import re
from pathlib import Path


AMOUNT_PATTERN = re.compile(r"\d[\d,]*(?:\.\d+)?")
SUPPORTED_TYPES = {
    "owner_investment",
    "equipment_purchase_cash",
    "revenue_mixed",
    "depreciation",
    "debt_borrowing",
    "interest_paid",
}


def remove_date(text):
    """Strip a leading date-like prefix such as 2026-07-01 from a note."""
    return re.sub(r"^\d{4}-\d{2}-\d{2}\s*", "", text).strip()


def extract_amounts(text):
    """Extract monetary amounts from text, ignoring dates and punctuation."""
    cleaned_text = remove_date(text)
    return [float(value.replace(",", "")) for value in AMOUNT_PATTERN.findall(cleaned_text)]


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


def build_incomplete_payload(lines):
    transactions = []
    unparsed_lines = []

    for line_number, raw_line in enumerate(lines, start=1):
        text = raw_line.strip()
        if not text or text.startswith("#"):
            continue

        transaction_type = classify_transaction(text)
        amounts = extract_amounts(text)

        if transaction_type is None or not amounts:
            unparsed_lines.append(
                {
                    "source_line": line_number,
                    "source_text": text,
                    "reason": "unrecognized_or_missing_amount",
                }
            )
            continue

        transactions.append(
            {
                "id": f"TX-{len(transactions) + 1:03d}",
                "source_line": line_number,
                "source_text": text,
                "type": transaction_type,
                "amounts": {"total": amounts[0]},
                "confidence": 1.0,
                "requires_review": False,
            }
        )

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

