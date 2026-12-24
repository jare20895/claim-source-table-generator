# Validation

Validation was run locally from `data-intelligence/claim-source-table-generator`.

## Automated Tests

Command:

```bash
PYTHONPATH=src python -m pytest
```

Input:

- `examples/happy-path.json`
- `examples/edge-case.json`
- `examples/invalid-input.json`
- `examples/expected-report.md`

Output:

```text
collected 5 items
tests/test_core.py ..... [100%]
5 passed in 0.12s
```

Why this is correct: the tests verify sourced and missing claims, unknown cited sources, structured validation errors, Markdown rendering against the expected fixture, and CLI JSON file output.

## Static Check

Command:

```bash
PYTHONPATH=src python -m compileall src tests
```

Output:

```text
Listing 'src'...
Listing 'src/claim_source_table_generator'...
Listing 'tests'...
Compiling 'tests/test_core.py'...
```

Why this is correct: all package and test modules compiled successfully with no syntax errors.

## Happy Path Markdown Demo

Command:

```bash
PYTHONPATH=src python -m claim_source_table_generator.cli --input examples/happy-path.json --format markdown
```

Input: `examples/happy-path.json`.

Output summary:

```text
Claims found: 3
Fully sourced: 2
Needs evidence: 1
C001 sourced by S1
C002 missing_source with missing evidence guidance
C003 sourced by S2
```

Why this is correct: the generated table separates cited claims from an unsupported operational claim and provides explicit remediation text.

## Edge Case JSON Demo

Command:

```bash
PYTHONPATH=src python -m claim_source_table_generator.cli --input examples/edge-case.json --format json
```

Input: `examples/edge-case.json`.

Output summary:

```json
{
  "claim_count": 2,
  "sourced_count": 1,
  "needs_evidence_count": 1
}
```

The first claim was marked `unknown_source` for `S9`; the second claim was marked `sourced` for `S1`.

Why this is correct: the tool distinguishes an unknown cited source from a valid known source without performing any external retrieval.

## Invalid Input Demo

Command:

```bash
PYTHONPATH=src python -m claim_source_table_generator.cli --input examples/invalid-input.json --format json; test $? -eq 2
```

Input: `examples/invalid-input.json`.

Output:

```json
{
  "errors": [
    {"field": "document_id", "message": "field is required and must be a non-empty string"},
    {"field": "text", "message": "field is required and must be a non-empty string"},
    {"field": "sources[0].title", "message": "source title is required"},
    {"field": "sources[1].id", "message": "source id must be unique"}
  ]
}
```

Why this is correct: invalid fixtures return machine-readable field errors and exit with status code 2.

## Expected Report Check

Command:

```bash
PYTHONPATH=src python -m claim_source_table_generator.cli --input examples/happy-path.json --format markdown --output examples/generated-report.md
cmp -s examples/generated-report.md examples/expected-report.md && echo markdown_report_matches_expected
```

Output:

```text
markdown_report_matches_expected
```

Why this is correct: the generated Markdown report exactly matches the committed expected output.
