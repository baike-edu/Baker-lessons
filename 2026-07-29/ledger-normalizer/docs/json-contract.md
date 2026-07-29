# JSON contract

The top-level object contains:

| Field | Type | Purpose |
|---|---|---|
| `schema_version` | string | Payload contract version |
| `company` | string/null | Entity supplied through CLI |
| `period` | string/null | Reporting period supplied through CLI |
| `currency` | string | Currency code supplied through CLI |
| `status` | string | `ready` or `review_required` |
| `assumptions` | array | Important modeling boundaries |
| `transactions` | array | Recognized source lines and postings |
| `unparsed_lines` | array | Lines that need human classification |
| `statements` | object | The three linked financial statements |
| `reconciliations` | object | PASS/FAIL accounting checks |
| `warnings` | array | Negative or unusual balances |

## Normalized transaction

```json
{
  "id": "TX-003",
  "source_line": 4,
  "source_text": "完成服务收入 50000，收到现金 35000，其余 15000 记应收账款",
  "type": "revenue_mixed",
  "confidence": 0.98,
  "postings": [
    {"account": "cash", "debit": 35000, "credit": 0},
    {"account": "accounts_receivable", "debit": 15000, "credit": 0},
    {"account": "revenue", "debit": 0, "credit": 50000}
  ],
  "cash_flow": {"category": "operating", "amount": 35000}
}
```

Amounts are JSON numbers. The engine uses Python `Decimal` internally and converts integral amounts to integers in the payload.

## Accounting checks

- `balance_sheet_balances`: total assets equal total liabilities and equity.
- `cash_reconciles`: reported cash equals opening cash plus CFO, CFI, and CFF.
- `indirect_cfo_reconciles`: CFO equals Net Income plus non-cash depreciation and working-capital adjustments.
- `journal_entries_balance`: total debits equal total credits for every normalized transaction.

Consumers should reject or quarantine a payload when any check fails or when `status` is `review_required`.

