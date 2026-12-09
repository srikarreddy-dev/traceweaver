"""Reproducible local SQLite ingestion and indexed-query benchmark."""
from __future__ import annotations

import argparse
import json
import platform
import sqlite3
import sys
from collections.abc import Callable, Iterator
from math import ceil
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter
from typing import Any

from .models import Span
from .storage import TraceStore


def synthetic_spans(count: int, trace_count: int) -> Iterator[Span]:
    if type(count) is not int or not 1 <= count <= 1_000_000:
        raise ValueError("spans must be 1..1000000")
    if type(trace_count) is not int or not 1 <= trace_count <= min(count, 100_000):
        raise ValueError("traces must be 1..min(spans, 100000)")
    base = 1_700_000_000_000_000_000
    for index in range(count):
        trace_index = index % trace_count
        local_index = index // trace_count
        start = base + local_index * 1_000_000 + trace_index * 1_000
        yield Span(
            trace_id=f"trace-{trace_index:08d}",
            span_id=f"span-{index:012d}",
            parent_span_id=(f"span-{index - trace_count:012d}" if local_index else None),
            name="tool.lookup" if index % 5 == 0 else "agent.run",
            start_ns=start,
            end_ns=start + 200_000 + (index % 13) * 1_000,
            status="error" if index % 97 == 0 else "ok",
            kind="tool" if index % 5 == 0 else "internal",
            attributes={"service.name": "traceweaver-benchmark",
                        "gen_ai.request.model": "synthetic-model",
                        "benchmark.iteration": index},
        )


def _percentile(values: list[float], percentile: float) -> float:
    ordered = sorted(values)
    return round(ordered[max(0, min(len(ordered) - 1, ceil(percentile * len(ordered)) - 1))], 6)


def _measure(callback: Callable[[], Any], repetitions: int) -> dict[str, float]:
    samples = []
    for _ in range(repetitions):
        start = perf_counter()
        callback()
        samples.append(perf_counter() - start)
    return {"p50_seconds": _percentile(samples, 0.50),
            "p95_seconds": _percentile(samples, 0.95)}


def _file_bytes(path: Path) -> int:
    return sum(item.stat().st_size for item in path.parent.glob(path.name + "*")
               if item.is_file())


def run_benchmark(database: str | Path | None = None, *, spans: int = 50_000,
                  traces: int = 1_000, batch_size: int = 1_000,
                  repetitions: int = 5) -> dict[str, Any]:
    if type(batch_size) is not int or not 1 <= batch_size <= 10_000:
        raise ValueError("batch_size must be 1..10000")
    if type(repetitions) is not int or not 1 <= repetitions <= 100:
        raise ValueError("repetitions must be 1..100")
    # Validate all settings before creating a directory or database.
    if type(spans) is not int or not 1 <= spans <= 1_000_000:
        raise ValueError("spans must be 1..1000000")
    if type(traces) is not int or not 1 <= traces <= min(spans, 100_000):
        raise ValueError("traces must be 1..min(spans, 100000)")
    temporary = None
    if database is None:
        temporary = TemporaryDirectory(prefix="traceweaver-bench-")
        path = Path(temporary.name) / "benchmark.db"
        retained = False
    else:
        path = Path(database)
        if path.exists():
            raise FileExistsError(f"benchmark database already exists: {path}")
        path.parent.mkdir(parents=True, exist_ok=True)
        retained = True
    try:
        import_start = perf_counter()
        inserted = 0
        with TraceStore(path) as store:
            pending = []
            for span in synthetic_spans(spans, traces):
                pending.append(span)
                if len(pending) >= batch_size:
                    inserted += store.import_spans(pending)["inserted"]
                    pending.clear()
            if pending:
                inserted += store.import_spans(pending)["inserted"]
            import_seconds = perf_counter() - import_start

            query_functions = {
                "trace_prefix": lambda: store.search_spans(
                    trace_id_prefix="trace-000000", limit=50),
                "operation_prefix": lambda: store.search_spans(name_prefix="tool", limit=50),
                "error_status": lambda: store.search_spans(status="error", limit=50),
                "tool_kind": lambda: store.search_spans(kind="tool", limit=50),
                "trace_summaries": lambda: store.search_traces(limit=50),
            }
            queries = {name: _measure(callback, repetitions)
                       for name, callback in query_functions.items()}
            query_plans = {
                "status": [row["detail"] for row in store._connection.execute(
                    "EXPLAIN QUERY PLAN SELECT span_id FROM spans WHERE status = ? "
                    "ORDER BY start_ns LIMIT 50", ("error",))],
                "name_prefix": [row["detail"] for row in store._connection.execute(
                    "EXPLAIN QUERY PLAN SELECT span_id FROM spans "
                    "WHERE name LIKE ? ESCAPE '\\' ORDER BY start_ns LIMIT 50", ("tool%",))],
            }
            exported = sum(1 for _ in store.iter_spans(batch_size=500))
            verification = store.verify()
            summary = store.stats()
        size_bytes = _file_bytes(path)
        result = {
            "benchmark": "traceweaver-sqlite-v1",
            "environment": {"python": platform.python_version(),
                            "sqlite": sqlite3.sqlite_version,
                            "platform": platform.platform()},
            "configuration": {"spans_requested": spans, "traces_requested": traces,
                              "batch_size": batch_size, "query_repetitions": repetitions},
            "ingest": {"inserted": inserted, "seconds": round(import_seconds, 6),
                       "spans_per_second": round(inserted / import_seconds, 2)
                       if import_seconds else None},
            "queries": queries,
            "query_plans": query_plans,
            "exported_spans": exported,
            "database_bytes_including_sidecars": size_bytes,
            "database": str(path) if retained else "temporary (removed after benchmark)",
            "summary": summary,
            "verification": verification,
            "note": "Synthetic local benchmark; results depend on hardware, filesystem and SQLite build.",
        }
        return result
    finally:
        if temporary is not None:
            temporary.cleanup()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="traceweaver-bench")
    parser.add_argument("--spans", type=int, default=50_000)
    parser.add_argument("--traces", type=int, default=1_000)
    parser.add_argument("--batch-size", type=int, default=1_000)
    parser.add_argument("--repetitions", type=int, default=5)
    parser.add_argument("--database", type=Path,
                        help="New database path to retain; existing files are not overwritten")
    args = parser.parse_args(argv)
    try:
        result = run_benchmark(args.database, spans=args.spans, traces=args.traces,
                               batch_size=args.batch_size, repetitions=args.repetitions)
        print(json.dumps(result, indent=2, allow_nan=False))
        return 0 if result["verification"]["ok"] else 1
    except (OSError, ValueError, TypeError, sqlite3.Error) as error:
        print(f"traceweaver-bench: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
