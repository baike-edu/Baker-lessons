# Internal Review Notes｜内部复核材料

Confidential — do not distribute with the working files.

## Mandatory reconciliations

### Balance sheet

```text
FY2026 Assets = Cash 4 + A/R 32 + Inventory 18 + Net PPE 58 = 112
FY2026 L + E  = A/P 13 + Debt 45 + Other liabilities 6 + Equity 48 = 112
PASS
```

### Profit to operating cash

```text
Net Income                                      14
+ Depreciation (non-cash)                        6
− Increase in accounts receivable              14
− Increase in inventory                         6
+ Increase in accounts payable                   3
+ Increase in other operating liabilities       1
= Cash flow from operations                      4
```

Cash conversion is `4 / 14 = 28.6%`.

### Opening to ending cash

```text
Beginning cash                                  10
+ CFO                                             4
+ CFI                                           (24)
+ CFF                                            14
= Ending cash                                     4
```

## Important linkages

- **Net Income:** $14m enters the cash flow statement as the indirect-method starting point. Equity increased only $8m because $6m dividends were paid: `40 + 14 − 6 = 48`.
- **A/R:** rose $14m. Revenue was recognized before cash collection, reducing CFO relative to profit.
- **Depreciation:** reduced Net Income by $6m and Net PPE, but caused no current-period cash outflow, so it is added back in CFO.
- **CapEx:** $24m cash outflow appears in CFI. It increased PPE rather than immediately reducing profit: `40 beginning PPE + 24 CapEx − 6 depreciation = 58 ending PPE`.
- **Debt:** new borrowing increased cash and debt by $20m and appears in CFF. It is not revenue. Higher debt also contributes to future interest expense.

## Track A — strong consulting answer

Example executive answer:

> FreshBite's $6m cash decline is not caused by losses: the business earned $14m, but $20m was absorbed by A/R and inventory and $24m funded expansion; $20m of new borrowing partly financed this gap, leaving cash at $4m and increasing liquidity risk.

The best diagnosis separates:

- **Growth investment:** $24m CapEx, largely for new stores. Potentially positive, but store-level returns are unverified.
- **Operating concern:** A/R rose 77.8%, much faster than 25% revenue growth. Approximate A/R days increased from `18/120 × 365 = 54.8` days to `32/150 × 365 = 77.9` days. This supports the late-payment comment.
- **Working-capital use:** inventory increased $6m, 50%, versus 25% revenue growth. More detail is required to identify new-store stocking versus weak controls or waste.
- **Financing response:** debt rose from $25m to $45m. Net debt rose from $15m to $41m. Borrowing supplied liquidity but did not fix cash conversion.

Possible 90-day actions:

1. Reduce A/R days toward 60 through collection ownership, overdue-account escalation, and tighter terms. A rough opportunity using FY2026 revenue is `(77.9 − 60) / 365 × 150 ≈ $7.4m`; label this an estimate, not a forecast.
2. Review inventory by store/SKU and set a target after separating new-store opening stock from recurring inventory.
3. Gate remaining CapEx using store-level payback/return thresholds and produce a 13-week cash forecast.

Good additional data requests include A/R aging by customer, bad-debt history, inventory by store/SKU, committed CapEx, store-level investment returns, debt maturity/covenant schedule, and a weekly cash forecast.

Extending supplier terms may help cash temporarily, but A/P provided only $3m during FY2026 and cannot by itself address collection, inventory, CapEx, and leverage risks.

## Track B — strong research answer

- Revenue growth: `(150 / 120) − 1 = 25.0%`.
- Net Income growth: `(14 / 12) − 1 = 16.7%`.
- CFO conversion: `4 / 14 = 28.6%`, weak for the period.
- Net debt: FY2025 `25 − 10 = 15`; FY2026 `45 − 4 = 41`.
- Earnings-quality assessment: **deteriorating**, because cash conversion is weak, A/R and inventory grew faster than revenue, and expansion required more debt. The team should acknowledge that one year is insufficient to establish a permanent trend.

Strong earnings-call questions:

1. What percentage of A/R is past due, and when does management expect A/R days to return toward contracted terms?
2. What sales, margin, and payback have the ten new stores achieved versus the investment case?
3. What are current covenant headroom, debt maturity dates, and the expected interest cost of the new facility?

A rating is not supportable because the case lacks forecasts, valuation multiples, share count/price, competitive context, and a cost of capital.

## Scoring rubric (20 points)

| Category | Points | What “excellent” looks like |
|---|---:|---|
| Accounting accuracy | 5 | All three reconciliations pass |
| Insight | 5 | Separates growth, operations, and financing; quantifies drivers |
| Executive communication | 4 | Conclusion-first, one page, clear “so what” |
| Recommendations/questions | 3 | Specific, testable, and tied to findings |
| AI judgment | 3 | Documents one AI suggestion and independently verifies it |
