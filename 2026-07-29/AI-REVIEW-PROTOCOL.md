# AI Review Protocol｜AI 审阅流程

In this assignment, AI functions as a fast but unreliable junior analyst. The team remains accountable for the deliverable.

## Allowed workflow

1. Team calculates the bridges without AI.
2. Team gives AI the case facts and its draft conclusion.
3. AI is asked to act as a skeptical manager and identify weaknesses.
4. Team accepts or rejects each AI comment with evidence.
5. Team runs the three accounting checks again before submission.

## Reviewer prompt

```text
You are a skeptical engagement manager reviewing a first-year analyst's work.
Use only the facts pasted below; do not invent company or industry data.

Review the draft for:
1. numerical errors;
2. confusion between profit and cash;
3. claims that lack evidence;
4. failure to distinguish a growth investment from an operating problem;
5. recommendations that have no owner, metric, or timeline.

Independently show PASS or FAIL for:
- Assets = Liabilities + Equity;
- beginning cash + CFO + CFI + CFF = ending cash;
- indirect CFO reconciliation from Net Income.

Return a review table: issue, evidence, severity, proposed correction.
Do not write the final deliverable for me.

[PASTE CASE FACTS AND TEAM DRAFT]
```

## Required AI audit trail

At the bottom of the submission, add:

```text
AI suggested: ______________________________
We accepted/rejected it because: ___________
Evidence checked by a human: ______________
```
