"""Command-line interface for the local TraceWeaver SQLite store."""
from __future__ import annotations

import argparse
import json
import sqlite3
import sys
from dataclasses import asdict
from pathlib import Path

from .ingest import read_jsonl
from .storage import TraceStore


def _write_json(value) -> None:
    print(json.dumps(value, indent=2, ensure_ascii=True, allow_nan=False))


def _add_page(parser) -> None:
    parser.add_argument("--limit", type=int, default=50, help="Page size (1..500)")
    parser.add_argument("--offset", type=int, default=0, help="Number of matching records to skip")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="traceweaver-store",
        description="Persist, search, inspect and export local TraceWeaver spans.",
    )
    commands = parser.add_subparsers(dest="command", required=True)

    init = commands.add_parser("init", help="Create or validate a local SQLite database")
    init.add_argument("database", type=Path)

    ingest = commands.add_parser("import", help="Atomically import JSONL spans")
    ingest.add_argument("database", type=Path)
    ingest.add_argument("input", type=Path)

    search = commands.add_parser("search", help="Search spans using indexed filters")
    search.add_argument("database", type=Path)
    search.add_argument("--trace-id-prefix")
    search.add_argument("--name-prefix")
    search.add_argument("--status")
    search.add_argument("--kind")
    search.add_argument("--since-ns", type=int)
    search.add_argument("--until-ns", type=int)
    _add_page(search)

    traces = commands.add_parser("traces", help="List trace summaries")
    traces.add_argument("database", type=Path)
    traces.add_argument("--trace-id-prefix")
    traces.add_argument("--since-ns", type=int)
    traces.add_argument("--until-ns", type=int)
    _add_page(traces)

    show = commands.add_parser("show", help="Show every span in one trace")
    show.add_argument("database", type=Path)
    show.add_argument("trace_id")

    export = commands.add_parser("export", help="Export all stored spans as JSONL")
    export.add_argument("database", type=Path)
    export.add_argument("--output", type=Path,
                        help="New output file; existing files are never overwritten")

    stats = commands.add_parser("stats", help="Show database counts")
    stats.add_argument("database", type=Path)

    check = commands.add_parser("check", help="Run SQLite integrity_check")
    check.add_argument("database", type=Path)

    args = parser.parse_args(argv)
    try:
        with TraceStore(args.database) as store:
            if args.command == "init":
                _write_json({"database": str(args.database), **store.stats(),
                             "integrity": store.integrity_check()})
            elif args.command == "import":
                result = store.import_spans(read_jsonl(args.input))
                _write_json({**result, **store.stats()})
            elif args.command == "search":
                rows, total = store.search_spans(
                    trace_id_prefix=args.trace_id_prefix, name_prefix=args.name_prefix,
                    status=args.status, kind=args.kind, since_ns=args.since_ns,
                    until_ns=args.until_ns, limit=args.limit, offset=args.offset)
                _write_json({"total": total, "limit": args.limit, "offset": args.offset,
                             "results": [span.to_dict() for span in rows]})
            elif args.command == "traces":
                rows, total = store.search_traces(
                    trace_id_prefix=args.trace_id_prefix, since_ns=args.since_ns,
                    until_ns=args.until_ns, limit=args.limit, offset=args.offset)
                _write_json({"total": total, "limit": args.limit, "offset": args.offset,
                             "results": rows})
            elif args.command == "show":
                _write_json([span.to_dict() for span in store.get_trace(args.trace_id)])
            elif args.command == "export":
                if args.output:
                    with args.output.open("x", encoding="utf-8") as handle:
                        for span in store.iter_spans():
                            handle.write(json.dumps(asdict(span), allow_nan=False) + "\n")
                else:
                    for span in store.iter_spans():
                        print(json.dumps(asdict(span), allow_nan=False))
                    print("Exported spans to stdout.", file=sys.stderr)
                if args.output:
                    _write_json({"exported": store.stats()["span_count"], "output": str(args.output)})
            elif args.command == "stats":
                _write_json(store.stats())
            elif args.command == "check":
                result = store.integrity_check()
                _write_json({"integrity": result})
                return 0 if result == "ok" else 1
    except (OSError, ValueError, TypeError, OverflowError, sqlite3.Error, json.JSONDecodeError) as error:
        print(f"traceweaver-store: {error}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
