import json
from pathlib import Path

import pytest

from claim_source_table_generator.cli import main
from claim_source_table_generator.core import ValidationError, analyze_document, render_markdown


ROOT = Path(__file__).resolve().parents[1]


def load_fixture(name: str):
    return json.loads((ROOT / "examples" / name).read_text(encoding="utf-8"))


def test_analyze_document_marks_sourced_and_missing_claims():
    report = analyze_document(load_fixture("happy-path.json"))

    assert report["summary"]["claim_count"] == 3
    assert report["summary"]["sourced_count"] == 2
    assert report["summary"]["needs_evidence_count"] == 1
    assert report["claims"][1]["status"] == "missing_source"
    assert report["claims"][1]["missing_evidence"] == "Add a source citation or remove the unsupported claim."


def test_unknown_source_is_reported_separately():
    report = analyze_document(load_fixture("edge-case.json"))

    assert report["summary"]["claim_count"] == 2
    assert report["claims"][0]["status"] == "unknown_source"
    assert report["claims"][0]["unknown_source_ids"] == ["S9"]
    assert report["claims"][1]["status"] == "sourced"


def test_invalid_input_returns_all_field_errors():
    with pytest.raises(ValidationError) as exc:
        analyze_document(load_fixture("invalid-input.json"))

    fields = {error["field"] for error in exc.value.errors}
    assert {"document_id", "text", "sources[0].title", "sources[1].id"}.issubset(fields)


def test_markdown_matches_expected_fixture():
    report = analyze_document(load_fixture("happy-path.json"))

    assert render_markdown(report) == (ROOT / "examples" / "expected-report.md").read_text(encoding="utf-8")


def test_cli_writes_json_output(tmp_path):
    output_path = tmp_path / "report.json"
    exit_code = main([
        "--input",
        str(ROOT / "examples" / "happy-path.json"),
        "--format",
        "json",
        "--output",
        str(output_path),
    ])

    assert exit_code == 0
    report = json.loads(output_path.read_text(encoding="utf-8"))
    assert report["summary"]["document_id"] == "brief-2026-05"
