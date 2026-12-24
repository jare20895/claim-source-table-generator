from __future__ import annotations

from dataclasses import dataclass
import re
from typing import Any


class ValidationError(ValueError):
    """Raised when the input document does not match the local fixture contract."""

    def __init__(self, errors: list[dict[str, str]]) -> None:
        super().__init__("invalid input")
        self.errors = errors


@dataclass(frozen=True)
class Source:
    source_id: str
    title: str
    url: str | None = None


SENTENCE_PATTERN = re.compile(r"[^.!?\n]+[.!?]?", re.MULTILINE)
CITATION_PATTERN = re.compile(r"\[([A-Za-z][A-Za-z0-9_-]{0,24})\]")
CLAIM_CUES = re.compile(
    r"\b(is|are|was|were|will|should|must|has|have|had|increases?|reduces?|"
    r"requires?|supports?|contains?|shows?|reports?|costs?|takes?|exceeds?)\b",
    re.IGNORECASE,
)


def validate_payload(payload: Any) -> dict[str, Any]:
    errors: list[dict[str, str]] = []
    if not isinstance(payload, dict):
        raise ValidationError([{"field": "$", "message": "input must be a JSON object"}])

    required_strings = ["document_id", "title", "text"]
    for field in required_strings:
        value = payload.get(field)
        if not isinstance(value, str) or not value.strip():
            errors.append({"field": field, "message": "field is required and must be a non-empty string"})

    sources = payload.get("sources")
    if not isinstance(sources, list):
        errors.append({"field": "sources", "message": "field is required and must be a list"})
    else:
        seen: set[str] = set()
        for index, source in enumerate(sources):
            prefix = f"sources[{index}]"
            if not isinstance(source, dict):
                errors.append({"field": prefix, "message": "source must be an object"})
                continue
            source_id = source.get("id")
            title = source.get("title")
            url = source.get("url")
            if not isinstance(source_id, str) or not source_id.strip():
                errors.append({"field": f"{prefix}.id", "message": "source id is required"})
            elif source_id in seen:
                errors.append({"field": f"{prefix}.id", "message": "source id must be unique"})
            else:
                seen.add(source_id)
            if not isinstance(title, str) or not title.strip():
                errors.append({"field": f"{prefix}.title", "message": "source title is required"})
            if url is not None and not isinstance(url, str):
                errors.append({"field": f"{prefix}.url", "message": "source url must be a string when provided"})

    if errors:
        raise ValidationError(errors)
    return payload


def split_sentences(text: str) -> list[str]:
    return [match.group(0).strip() for match in SENTENCE_PATTERN.finditer(text) if match.group(0).strip()]


def is_claim(sentence: str) -> bool:
    if sentence.endswith("?"):
        return False
    return bool(CLAIM_CUES.search(sentence) or CITATION_PATTERN.search(sentence) or re.search(r"\d", sentence))


def clean_claim(sentence: str) -> str:
    return re.sub(r"\s+", " ", sentence).strip()


def analyze_document(payload: Any) -> dict[str, Any]:
    document = validate_payload(payload)
    sources = [
        Source(source_id=source["id"].strip(), title=source["title"].strip(), url=source.get("url"))
        for source in document["sources"]
    ]
    source_lookup = {source.source_id: source for source in sources}

    rows: list[dict[str, Any]] = []
    for index, sentence in enumerate(split_sentences(document["text"]), start=1):
        if not is_claim(sentence):
            continue
        claim = clean_claim(sentence)
        citations = CITATION_PATTERN.findall(claim)
        known = [citation for citation in citations if citation in source_lookup]
        unknown = [citation for citation in citations if citation not in source_lookup]
        if known and not unknown:
            status = "sourced"
            missing_evidence = ""
        elif known and unknown:
            status = "partially_sourced"
            missing_evidence = "Unknown cited source(s): " + ", ".join(unknown)
        elif unknown:
            status = "unknown_source"
            missing_evidence = "Cited source is not listed: " + ", ".join(unknown)
        else:
            status = "missing_source"
            missing_evidence = "Add a source citation or remove the unsupported claim."

        rows.append(
            {
                "claim_id": f"C{len(rows) + 1:03d}",
                "sentence_index": index,
                "claim": claim,
                "status": status,
                "source_ids": known,
                "unknown_source_ids": unknown,
                "missing_evidence": missing_evidence,
            }
        )

    summary = {
        "document_id": document["document_id"],
        "title": document["title"],
        "claim_count": len(rows),
        "sourced_count": sum(1 for row in rows if row["status"] == "sourced"),
        "needs_evidence_count": sum(1 for row in rows if row["status"] != "sourced"),
        "source_count": len(sources),
    }
    return {
        "summary": summary,
        "sources": [source.__dict__ for source in sources],
        "claims": rows,
        "safe_public_boundary": "Static analysis only; no source retrieval backend.",
    }


def render_markdown(report: dict[str, Any]) -> str:
    summary = report["summary"]
    lines = [
        f"# Claim Source Table: {summary['title']}",
        "",
        f"- Document ID: `{summary['document_id']}`",
        f"- Claims found: {summary['claim_count']}",
        f"- Fully sourced: {summary['sourced_count']}",
        f"- Needs evidence: {summary['needs_evidence_count']}",
        f"- Safe boundary: {report['safe_public_boundary']}",
        "",
        "| Claim ID | Status | Sources | Claim | Missing Evidence |",
        "| --- | --- | --- | --- | --- |",
    ]
    for row in report["claims"]:
        sources = ", ".join(row["source_ids"]) if row["source_ids"] else "-"
        missing = row["missing_evidence"] or "-"
        lines.append(
            "| {claim_id} | {status} | {sources} | {claim} | {missing} |".format(
                claim_id=row["claim_id"],
                status=row["status"],
                sources=_escape_md(sources),
                claim=_escape_md(row["claim"]),
                missing=_escape_md(missing),
            )
        )
    return "\n".join(lines) + "\n"


def _escape_md(value: str) -> str:
    return value.replace("|", "\\|").replace("\n", " ")
