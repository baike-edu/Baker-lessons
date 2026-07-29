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

## Files

- `examples/client_notes_zh.txt` — source notes received from the client
- `starter.py` — minimal starting code
- `BUILD-GUIDE.md` — build stages, accounting requirements, and completion checks

Use only Python's standard library for the first version. Do not silently discard or guess an unsupported line.

