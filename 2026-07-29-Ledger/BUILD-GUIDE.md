# Build Guide｜开发指南

## Final objective

Turn every usable TXT line into a traceable transaction, post it using double-entry accounting, and generate three linked financial statements in JSON.

```text
TXT notes
   ↓
Transaction extraction
   ↓
Normalized transaction schema
   ↓
Debit / credit postings
   ↓
Account balances
   ↓
Three statements + reconciliation checks
   ↓
JSON
```

Do not try to build everything at once. Complete the stages in order and make one Git commit after each stage.

## Stage 1 — Define the transaction schema

Replace the loose starter output with a consistent object for each transaction.

Minimum fields:

```json
{
  "id": "TX-001",
  "source_line": 2,
  "source_text": "创始人投入现金 100000",
  "type": "owner_investment",
  "amounts": {"total": 100000},
  "confidence": 1.0,
  "requires_review": false
}
```

Decide which transaction types the system supports. Start with:

- `owner_investment`
- `equipment_purchase_cash`
- `revenue_mixed`
- `depreciation`
- `debt_borrowing`
- `interest_paid`

Acceptance check: every non-empty input line either becomes a normalized transaction or appears in `unparsed_lines`.

## Stage 2 — Improve the TXT parser

The starter only uses keywords and extracts every number it sees. Improve it so that it:

1. removes a date before reading monetary amounts;
2. supports commas and decimals;
3. distinguishes the transaction total from cash and A/R amounts;
4. rejects inconsistent input such as revenue 50,000, cash 30,000, A/R 10,000;
5. preserves line numbers and original text.

Write small functions such as:

```python
remove_date(text)
extract_amounts(text)
classify_transaction(text)
validate_transaction(transaction)
```

Do not let one large function handle the whole process.

## Stage 3 — Create journal entries

Map each approved transaction type to balanced debit and credit postings. The parser should not create arbitrary account names.

Example:

```text
Owner invests cash 100,000
Debit  Cash                  100,000
Credit Contributed Capital             100,000
```

Create an approved chart of accounts:

```text
Assets:      Cash, Accounts Receivable, PPE
Liabilities: Debt
Equity:      Contributed Capital
Revenue:     Revenue
Expenses:    Depreciation Expense, Interest Expense
Contra asset: Accumulated Depreciation
```

Required test for every transaction:

```python
sum(debits) == sum(credits)
```

If it fails, stop statement generation and return `review_required`.

## Stage 4 — Calculate account balances

Create a ledger dictionary and apply every posting. Remember:

- assets and expenses normally increase with debits;
- liabilities, equity, and revenue normally increase with credits;
- accumulated depreciation reduces PPE;
- revenue and expense accounts close into retained earnings for the Balance Sheet.

Keep monetary calculations precise. `Decimal` is safer than `float`.

## Stage 5 — Build the three statements

### Income Statement

```text
Revenue
− Depreciation Expense
− Interest Expense
= Net Income
```

### Balance Sheet

```text
Cash + A/R + Net PPE = Debt + Contributed Capital + Retained Earnings
```

### Cash Flow Statement

Classify cash movements:

- operating: customer collections and interest paid;
- investing: equipment purchase;
- financing: owner investment and borrowing.

The Cash Flow Statement must explain the change in the Cash account.

## Stage 6 — Add reconciliation checks

Return an explicit `pass`, `difference`, and supporting numbers for each check:

1. `Assets = Liabilities + Equity`
2. `Ending Cash = Beginning Cash + CFO + CFI + CFF`
3. `CFO = Net Income + Depreciation − Increase in A/R`
4. total debits equal total credits for every transaction

For the supplied notes, the completed system should reach:

```text
Net Income:    43,000
CFO:           33,000
Ending Cash:  123,000
Total Assets: 163,000
```

Do not hard-code these totals; changing an input amount must change the output.

## Stage 7 — Finalize the JSON API payload

Recommended top-level shape:

```json
{
  "schema_version": "1.0",
  "status": "ready",
  "transactions": [],
  "unparsed_lines": [],
  "statements": {
    "income_statement": {},
    "balance_sheet": {},
    "cash_flow_statement": {}
  },
  "reconciliations": {},
  "warnings": []
}
```

Set `status` to `review_required` when a line is unparsed, an amount is ambiguous, or a reconciliation fails.

## Stage 8 — Add AI carefully

First complete a deterministic version. Then let an AI model convert flexible wording into the normalized transaction schema.

The AI layer may propose:

- transaction type;
- extracted amounts;
- confidence;
- ambiguities.

The AI layer must not:

- directly calculate final statements;
- invent missing amounts;
- create new account names;
- mark its own reconciliation as passed.

The Python accounting engine remains responsible for journal entries, statement totals, and checks.

## Suggested responsibilities

- Input engineer: parsing and normalized schema
- Accounting engineer: journal-entry mappings and ledger
- Reporting engineer: three statements and JSON
- Reviewer: test cases, reconciliations, and AI risk review

## Final review

Test at least these cases:

- the supplied TXT file;
- an unknown sentence;
- a line without an amount;
- mixed revenue where cash plus A/R does not equal total revenue;
- an amount containing commas and decimals;
- a changed transaction amount to prove totals are not hard-coded.

