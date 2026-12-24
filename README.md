# claim-source-table-generator

`claim-source-table-generator` is a local Python CLI that scans prose for source-sensitive claims and generates a review table showing which claims cite known sources and which need evidence.

## What It Does

The v1 tool:

- Reads a local JSON fixture containing document text and an explicit source list
- Splits prose into deterministic sentence-level candidate claims
- Marks claims as `sourced`, `missing_source`, `unknown_source`, or `partially_sourced`
- Emits either Markdown for human review or JSON for agent workflows
- Returns structured JSON errors for invalid input

## Input Contract

```json
{
  "document_id": "brief-2026-05",
  "title": "Cloud Migration Brief",
  "text": "The pilot migration reduced nightly batch time by 37% [S1].",
  "sources": [
    {
      "id": "S1",
      "title": "Pilot Migration Measurement Notes",
      "url": "https://example.test/pilot-notes"
    }
  ]
}
```

Only local fixture files are read. Citations use bracketed source ids such as `[S1]`.

## Safe Public Boundary

This project performs static analysis only. It does not retrieve sources, verify source contents, connect to external accounts, process live customer data, or operate as an approvals workflow.

## Local Development

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
```

## Usage

Generate Markdown:

```bash
claim-source-table-generator --input examples/happy-path.json --format markdown
```

Generate JSON:

```bash
claim-source-table-generator --input examples/happy-path.json --format json
```

Write a report file:

```bash
claim-source-table-generator \
  --input examples/happy-path.json \
  --format markdown \
  --output examples/generated-report.md
```

## Example Output

```markdown
| Claim ID | Status | Sources | Claim | Missing Evidence |
| --- | --- | --- | --- | --- |
| C001 | sourced | S1 | The pilot migration reduced nightly batch time by 37% [S1]. | - |
| C002 | missing_source | - | The team will expand the cutover checklist to include rollback owners. | Add a source citation or remove the unsupported claim. |
```

## Non-Goals

- No live source retrieval
- No browser or account integration
- No private policy engine
- No autonomous fact checking
- No hosted service

## Test

```bash
python -m pytest
```
