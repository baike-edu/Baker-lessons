# Ledger Normalizer

Turn informal transaction notes into normalized accounting records, three financial statements, and a lightweight JSON payload.

## Request

Finance teams often receive transaction information as chat messages, copied notes, or plain-text files rather than a clean ledger. The objective is to convert those notes into a reviewable accounting package without silently inventing missing information.

Input:

```text
2026-07-01 创始人投入现金 100000
2026-07-02 用现金 30000 购买设备
2026-07-10 完成服务收入 50000，收到现金 35000，其余 15000 记应收账款
2026-07-31 计提折旧 5000
2026-07-31 从银行借款 20000
2026-07-31 支付利息 2000
```

Output:

- normalized transactions and double-entry postings;
- Income Statement;
- Balance Sheet;
- Cash Flow Statement;
- JSON suitable for an API or downstream model;
- warnings and unparsed lines requiring human review;
- automated reconciliation results.

## Run

Requires Python 3.10+ and no third-party packages.

```bash
cd 2026-07-29/ledger-normalizer
python3 src/statement_builder.py examples/client_notes_zh.txt \
  --company "Northstar Studio" \
  --period "2026-07" \
  --output output/statements.json
```

Preview the result in the terminal by omitting `--output`.

```bash
python3 src/statement_builder.py examples/client_notes_en.txt
```

Run the checks:

```bash
python3 -m unittest discover -s tests -v
```

## Working assumptions

- One transaction per line.
- Opening balances are zero.
- Amounts use one currency and may contain commas or decimals.
- Taxes are ignored unless support is added explicitly.
- A line is never discarded silently: unsupported lines appear in `unparsed_lines`.
- Rules are intentionally transparent. An AI extraction layer may propose normalized transactions, but the accounting engine and reconciliations remain deterministic.

## Supported notes

The current rule set recognizes English and Chinese wording for:

- owner investment / 股东投入；
- bank borrowing / 银行借款；
- equipment purchased for cash / 现金购买设备；
- revenue received in cash or recorded as A/R / 现金或赊销收入；
- A/R collection / 收回应收账款；
- depreciation / 折旧；
- rent, salary, utilities, marketing, and other operating cash expenses；
- interest paid / 支付利息；
- inventory bought for cash or on credit / 现金或赊购库存；
- A/P payment / 支付应付账款；
- dividends / 股利。

## Required review

Before using the JSON downstream, confirm:

1. `balance_sheet_balances.pass` is `true`;
2. `cash_reconciles.pass` is `true`;
3. `indirect_cfo_reconciles.pass` is `true`;
4. `unparsed_lines` is empty;
5. no account balance that should normally be positive is unexpectedly negative.

The JSON contract is documented in [`docs/json-contract.md`](docs/json-contract.md). The recommended AI boundary is documented in [`docs/ai-extraction-boundary.md`](docs/ai-extraction-boundary.md).
