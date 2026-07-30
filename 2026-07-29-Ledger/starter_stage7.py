#!/usr/bin/env python3
"""Expose the completed accounting engine as a stable JSON API payload."""

import argparse
import json
from decimal import Decimal
from pathlib import Path

import starter as accounting_engine


def _json_number(value):
    """Convert one exact internal amount at the public JSON boundary."""
    if value == value.to_integral_value():
        return int(value)
    return float(value)


def _json_compatible(value):
    """Recursively convert internal Decimal values into JSON number types."""
    if isinstance(value, Decimal):
        return _json_number(value)
    if isinstance(value, dict):
        return {key: _json_compatible(item) for key, item in value.items()}
    if isinstance(value, list):
        return [_json_compatible(item) for item in value]
    return value


def _payload_warnings(internal_payload):
    """Build API warnings for every condition that requires review."""
    warnings = []
    unparsed_lines = internal_payload["unparsed_lines"]
    if unparsed_lines:
        warnings.append(
            {
                "code": "unparsed_lines",
                "message": f"{len(unparsed_lines)} input line(s) require review",
                "count": len(unparsed_lines),
                "source_lines": [
                    item["source_line"] for item in unparsed_lines
                ],
            }
        )

    journal_review_ids = [
        transaction["id"]
        for transaction in internal_payload["transactions"]
        if transaction.get("requires_review")
    ]
    if journal_review_ids:
        warnings.append(
            {
                "code": "journal_entries_require_review",
                "message": "One or more journal entries require review",
                "transaction_ids": journal_review_ids,
            }
        )

    failed_reconciliations = [
        name
        for name, check in internal_payload["reconciliations"].items()
        if not check["pass"]
    ]
    if failed_reconciliations:
        warnings.append(
            {
                "code": "reconciliation_failed",
                "message": "One or more reconciliation checks failed",
                "checks": failed_reconciliations,
            }
        )
    return warnings


def build_payload(lines):
    """Return the stable, directly JSON-serializable public API payload."""
    internal_payload = accounting_engine.build_incomplete_payload(lines)
    public_payload = {
        "schema_version": internal_payload["schema_version"],
        "status": internal_payload["status"],
        "transactions": internal_payload["transactions"],
        "unparsed_lines": internal_payload["unparsed_lines"],
        "statements": internal_payload["statements"],
        "reconciliations": internal_payload["reconciliations"],
        "warnings": _payload_warnings(internal_payload),
    }
    return _json_compatible(public_payload)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("input", type=Path)
    args = parser.parse_args()
    lines = args.input.read_text(encoding="utf-8").splitlines()
    print(
        json.dumps(
            build_payload(lines),
            ensure_ascii=False,
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
