from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

from .analyze import analyze_spans
from .ingest import read_jsonl
from .report import markdown_report


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="traceweaver", description="Analyze local AI-agent trace JSONL files.")
    parser.add_argument("input", help="Path to a JSONL file containing one span per line")
    parser.add_argument("--slow-ms", type=float, default=500.0, help="Slow-span threshold in milliseconds")
    parser.add_argument("--format", choices={"markdown", "json"}, default="markdown")
    parser.add_argument("--output", help="Write report to a file instead of stdout")
    args = parser.parse_args(argv)
    if not math.isfinite(args.slow_ms) or args.slow_ms < 0:
        parser.error("--slow-ms must be finite and non-negative")
    try:
        spans = list(read_jsonl(args.input))
        result = analyze_spans(spans, slow_ms=args.slow_ms)
        output = json.dumps(result, indent=2) if args.format == "json" else markdown_report(result)
        if args.output:
            Path(args.output).write_text(output, encoding="utf-8")
        else:
            print(output)
        return 0
    except (OSError, ValueError) as error:
        print(f"traceweaver: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
