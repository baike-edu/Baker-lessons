#!/usr/bin/env python3
"""Minimal starter: reads notes and produces an incomplete JSON payload."""

import argparse
import json
import re
from pathlib import Path


AMOUNT_PATTERN = re.compile(r"\d[\d,]*(?:\.\d+)?")


def extract_amounts(text):
    """Extract numbers. TODO: distinguish dates from monetary amounts."""
    return [float(value.replace(",", "")) for value in AMOUNT_PATTERN.findall(text)]


def guess_type(text):
    """Very small rule set. TODO: support and validate every required type."""
    if "投入现金" in text or "invested" in text.lower():
        return "owner_investment"
    if "收入" in text or "revenue" in text.lower():
        return "revenue"
    if "设备" in text or "equipment" in text.lower():
        return "equipment_purchase"
    return "unknown"


def build_incomplete_payload(lines):
    transactions = []
    for line_number, raw_line in enumerate(lines, start=1):
        text = raw_line.strip()
        if not text or text.startswith("#"):
            continue
        transactions.append(
            {
                "source_line": line_number,
                "source_text": text,
                "proposed_type": guess_type(text),
                "numbers_found": extract_amounts(text),
                # TODO: add validated fields, confidence, and review status.
            }
        )

    return {
        "schema_version": "0.1-starter",
        "status": "incomplete",
        "transactions": transactions,
        "unparsed_lines": [],  # TODO
        "statements": {
            "income_statement": {},  # TODO
            "balance_sheet": {},  # TODO
            "cash_flow_statement": {},  # TODO
        },
        "reconciliations": {},  # TODO
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("input", type=Path)
    args = parser.parse_args()
    lines = args.input.read_text(encoding="utf-8").splitlines()
    print(json.dumps(build_incomplete_payload(lines), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()

