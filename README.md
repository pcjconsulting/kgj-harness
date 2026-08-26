# Oil & Gas Bookkeeper Agent Harness

This Python harness follows the supplied dual-path workflow for Joint Interest
Billing (JIB) and Run Statement PDFs. It runs text and rendered-page extraction
independently through the OpenAI Agents SDK, validates both results with strict
Pydantic schemas, compares normalized values deterministically, and then either:

- writes a macro-free CSV under `output/approved/` when every field matches, or
- writes both payloads plus field-level discrepancies under `output/review/` for
  human review. No CSV is created for a mismatch.

Dates and numeric values are parsed before comparison, so `50.1` equals `50.10`
and `07/07/2026` equals `7/7/2026`. Strings, account names, line-item count, and
line-item order match exactly. Malformed/missing data raises an error.

## Prerequisites

- Python 3.11+
- Poppler (`pdftoppm`) for `pdf2image`
- An `OPENAI_API_KEY`

## Install and run

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e '.[dev]'
export OPENAI_API_KEY='...'

oilgas-bookkeeper --jib ./jib.pdf --run-statement ./run.pdf
```

Either document flag may be omitted. Flags are repeatable, which implements the
processing loop for multiple documents:

```bash
oilgas-bookkeeper --jib april.pdf --jib may.pdf --output-dir ./output
```

The defaults use `gpt-5.2` for both extraction paths. Override them without code
changes using `OPENAI_TEXT_MODEL` / `OPENAI_VISION_MODEL` or the corresponding
CLI flags. A frontier vision-capable model should be used for difficult scans.

Exit code `0` means all documents were approved, `2` means at least one requires
human review, and validation/API/rendering failures exit non-zero with an error.

## Output format

Each CSV contains exactly one summary row followed by one row per detail item.
Summary-only columns are blank on detail rows and detail-only columns are blank
on the summary row. CSV cannot contain VBA macros; formula-like string values are
also escaped to reduce spreadsheet formula-injection risk.

Run unit tests with:

```bash
pytest
```

