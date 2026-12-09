"""Offline TraceWeaver quickstart using synthetic spans and a temporary SQLite DB."""
from __future__ import annotations

import json
from pathlib import Path
from tempfile import TemporaryDirectory

from traceweaver import Span, TraceStore
from traceweaver.analyze import analyze_spans


def main() -> None:
    spans = [
        Span(trace_id="demo-trace", span_id="root", name="agent.run",
             start_ns=1_000_000_000, end_ns=1_500_000_000,
             attributes={"service.name": "quickstart"}),
        Span(trace_id="demo-trace", span_id="lookup", parent_span_id="root",
             name="knowledge_lookup", start_ns=1_100_000_000,
             end_ns=1_300_000_000, kind="tool",
             attributes={"tool.name": "knowledge_lookup"}),
    ]
    print("In-memory analysis:")
    print(json.dumps(analyze_spans(spans), indent=2))

    with TemporaryDirectory(prefix="traceweaver-quickstart-") as directory:
        database = Path(directory) / "traces.db"
        with TraceStore(database) as store:
            print("Import:", store.import_spans(spans))
            results, total = store.search_spans(kind="tool", limit=10)
            print(f"Tool spans: {total}")
            for span in results:
                print(f"  {span.name}: {span.duration_ms:.2f} ms")
            print("Verification:", json.dumps(store.verify()))


if __name__ == "__main__":
    main()
