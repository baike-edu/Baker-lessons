# Ledger

The finance team receives transaction records as an informal TXT file. Build a Python system that converts those notes into:

- normalized transactions;
- Income Statement;
- Balance Sheet;
- Cash Flow Statement;
- lightweight JSON for another service.

The supplied starter is intentionally incomplete. It can read the file, extract amounts, guess a few transaction types, and print JSON. It does **not** create journal entries or calculate the statements.

## Start

```bash
cd 2026-07-29-Ledger
python3 starter.py examples/client_notes_zh.txt
```

Then follow [`BUILD-GUIDE.md`](BUILD-GUIDE.md).

To practise the complete GitHub collaboration workflow, complete the small
[`PR-PRACTICE.md`](PR-PRACTICE.md) task on your own branch and open a Pull
Request.

## Files

- `examples/client_notes_zh.txt` — source notes received from the client
- `starter.py` — minimal starting code
- `BUILD-GUIDE.md` — build stages, accounting requirements, and completion checks
- `PR-PRACTICE.md` — a small branch, commit, push, and Pull Request exercise

