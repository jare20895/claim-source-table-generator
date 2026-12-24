from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

from .core import ValidationError, analyze_document, render_markdown


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="claim-source-table-generator",
        description="Generate a local claim/source evidence table from a JSON prose fixture.",
    )
    parser.add_argument("--input", required=True, help="Path to a local JSON document fixture.")
    parser.add_argument("--format", choices=["json", "markdown"], default="markdown", help="Output format.")
    parser.add_argument("--output", help="Optional path to write the generated report.")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    try:
        payload = json.loads(Path(args.input).read_text(encoding="utf-8"))
        report = analyze_document(payload)
    except FileNotFoundError:
        return _emit_error({"errors": [{"field": "input", "message": f"file not found: {args.input}"}]})
    except json.JSONDecodeError as exc:
        return _emit_error({"errors": [{"field": "input", "message": f"invalid JSON: {exc.msg}"}]})
    except ValidationError as exc:
        return _emit_error({"errors": exc.errors})

    rendered = json.dumps(report, indent=2, sort_keys=True) + "\n" if args.format == "json" else render_markdown(report)
    if args.output:
        Path(args.output).write_text(rendered, encoding="utf-8")
    else:
        sys.stdout.write(rendered)
    return 0


def _emit_error(payload: dict[str, object]) -> int:
    sys.stderr.write(json.dumps(payload, indent=2, sort_keys=True) + "\n")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
