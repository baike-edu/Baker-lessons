# AI extraction boundary

An AI layer can make the input more flexible, but it should not calculate the statements or post unrestricted journal entries.

## Recommended flow

```text
TXT notes
   ↓
AI extraction: propose transaction type + explicit fields
   ↓
Schema validation: reject missing/invalid values
   ↓
Deterministic accounting engine: create approved debit/credit postings
   ↓
Three statements + reconciliations
   ↓
Human review when confidence is low or a check fails
```

The model should select only from supported transaction types. The Python engine owns the mapping from each type to journal entries.

## Proposed extraction object

```json
{
  "source_line": 3,
  "transaction_type": "revenue_mixed",
  "fields": {
    "total_revenue": 50000,
    "cash_received": 35000,
    "accounts_receivable": 15000
  },
  "currency": "USD",
  "confidence": 0.94,
  "ambiguities": []
}
```

The engine must verify `total_revenue = cash_received + accounts_receivable`; the model's confidence does not replace that check.

## Extraction prompt

```text
Extract one accounting transaction from the source line.
Return JSON only. Do not create debit/credit entries and do not calculate any
financial statement totals. Select transaction_type only from the supplied
enum. Copy monetary values exactly. Use null for missing facts and list every
ambiguity. If more than one interpretation is reasonable, set
requires_human_review=true.

Allowed types:
owner_investment, debt_borrowing, equipment_purchase_cash, revenue_cash,
revenue_credit, revenue_mixed, accounts_receivable_collection, depreciation,
operating_expense_cash, interest_paid, inventory_purchase_cash,
inventory_purchase_credit, accounts_payable_payment, dividend, unsupported.

Source line: {{SOURCE_LINE}}
```

## Controls

- Reject fields not allowed for the selected transaction type.
- Reject totals that fail arithmetic constraints.
- Require review below a chosen confidence threshold.
- Preserve source text and line number for auditability.
- Never allow the model to mark its own reconciliation as passed.
- Track prompt/model versions when an external model is introduced.

