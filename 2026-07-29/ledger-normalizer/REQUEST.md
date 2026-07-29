# Incoming request

**From:** Finance Transformation Lead  
**Subject:** Convert client notes into API-ready financial statements

The client currently records transactions in plain-text notes. Build a first working version that converts a `.txt` file into normalized transactions and three linked statements.

The output must be machine-readable JSON because it will be passed to a reporting service later. The review team also needs to see which source line created each posting.

Acceptance criteria:

- preserve the original line and line number;
- create balanced debit/credit postings for every recognized transaction;
- generate the Income Statement, Balance Sheet, and Cash Flow Statement;
- expose unrecognized or ambiguous lines instead of guessing;
- run the accounting equation and cash-flow reconciliations automatically;
- process the supplied Chinese and English examples;
- require no paid API or external Python package.

Please include one recommendation for how an AI extraction step could be introduced safely without allowing the language model to control accounting totals.

