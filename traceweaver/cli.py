from __future__ import annotations

import argparse
import json
import math
import sys
from itertools import islice
from pathlib import Path

from .analyze import analyze_spans
from .ingest import read_jsonl
from .report import markdown_report
from .timeline import MAX_TIMELINE_SPANS, render_timeline


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="traceweaver", description="Analyze local AI-agent trace JSONL files.")
    parser.add_argument("input", help="Path to a JSONL file containing one span per line")
    parser.add_argument("--slow-ms", type=float, default=500.0, help="Slow-span threshold in milliseconds")
    parser.add_argument("--format", choices={"markdown", "json", "html"}, default="markdown")
    parser.add_argument("--output", help="Write report to a file instead of stdout")
    args = parser.parse_args(argv)
    if not math.isfinite(args.slow_ms) or args.slow_ms < 0:
        parser.error("--slow-ms must be finite and non-negative")
    try:
        source = read_jsonl(args.input)
        if args.format == "html":
            spans = list(islice(source, MAX_TIMELINE_SPANS + 1))
            output = render_timeline(spans)
        else:
            spans = list(source)
            result = analyze_spans(spans, slow_ms=args.slow_ms)
            output = json.dumps(result, indent=2) if args.format == "json" else markdown_report(result)
        if args.output:
            Path(args.output).write_text(output, encoding="utf-8")
        else:
            print(output)
        return 0
    except (OSError, ValueError, OverflowError) as error:
        print(f"traceweaver: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
