import sqlite3

import pytest

from traceweaver.models import Span
from traceweaver.storage import DuplicateSpanConflict, TraceStore


def span(trace="trace-a", identity="span-1", name="agent.run", start=100,
         end=300, status="ok", attributes=None):
    return Span(trace, identity, name, start, end, status=status,
                attributes=attributes or {"service.name": "demo"})


def test_import_deduplicates_and_updates_trace_summary(tmp_path):
    path = tmp_path / "nested" / "traces.db"
    with TraceStore(path) as store:
        result = store.import_spans([span(), span(), span(identity="span-2", name="tool.lookup",
                                                         start=150, end=250, status="error")])
        assert result == {"inserted": 2, "duplicates": 1, "traces_touched": 1}
        assert store.stats() == {"schema_version": 1, "trace_count": 1,
                                 "span_count": 2, "error_span_count": 1}
        traces, total = store.search_traces()
        assert total == 1
        assert traces[0]["latency_ms"] == 0.0
        assert traces[0]["span_count"] == 2
        assert traces[0]["error_count"] == 1
        assert store.integrity_check() == "ok"
        indexes = {row[1] for row in store._connection.execute("PRAGMA index_list(spans)")}
        assert {"idx_spans_trace_prefix", "idx_spans_name_start",
                "idx_spans_status_start", "idx_spans_kind_start"} <= indexes
    assert path.stat().st_mode & 0o777 == 0o600


def test_search_filters_prefix_wildcards_and_pagination(tmp_path):
    with TraceStore(tmp_path / "traces.db") as store:
        store.import_spans([
            span("abc-1", "s1", "agent.run"),
            span("abc-2", "s2", "agent.retry", start=400, end=500, status="error"),
            span("xyz-1", "s3", "tool.lookup", start=600, end=700),
            span("abc-%", "s4", "agent_%", start=800, end=900),
        ])
        rows, total = store.search_spans(trace_id_prefix="abc", name_prefix="agent",
                                         limit=1, offset=1)
        assert total == 3
        assert len(rows) == 1
        assert rows[0].trace_id == "abc-2"
        rows, total = store.search_spans(name_prefix="agent_")
        assert total == 1
        assert rows[0].name == "agent_%"
        rows, total = store.search_spans(status="ERROR")
        assert total == 1
        rows, total = store.search_spans(since_ns=600, until_ns=800)
        assert [row.span_id for row in rows] == ["s3", "s4"]


def test_conflicting_duplicate_rolls_back_entire_batch(tmp_path):
    with TraceStore(tmp_path / "traces.db") as store:
        store.import_spans([span()])
        with pytest.raises(DuplicateSpanConflict):
            store.import_spans([span("trace-b", "new"), span(name="changed")])
        assert store.stats()["trace_count"] == 1
        assert store.stats()["span_count"] == 1
        assert store.get_trace("trace-b") == []


def test_invalid_batch_rolls_back(tmp_path):
    with TraceStore(tmp_path / "traces.db") as store:
        def invalid_batch():
            yield span("trace-b", "new")
            yield span("trace-c", "bad", attributes={"nan": float("nan")})
        with pytest.raises(ValueError, match="Out of range"):
            store.import_spans(invalid_batch())
        assert store.stats()["span_count"] == 0
        assert store.stats()["trace_count"] == 0


def test_page_and_time_validation(tmp_path):
    with TraceStore(tmp_path / "traces.db") as store:
        for kwargs in ({"limit": 0}, {"limit": 501}, {"offset": -1},
                       {"since_ns": -1}, {"since_ns": 10, "until_ns": 1}):
            with pytest.raises(ValueError):
                store.search_spans(**kwargs)
        with pytest.raises(ValueError):
            store.search_traces(limit=0)


def test_export_is_streamable_and_trace_lookup(tmp_path):
    with TraceStore(tmp_path / "traces.db") as store:
        store.import_spans([span("b", "s2"), span("a", "s1", start=50, end=70)])
        assert [row.trace_id for row in store.get_trace("a")] == ["a"]
        assert [row.trace_id for row in store.iter_spans(batch_size=1)] == ["a", "b"]


def test_future_schema_is_rejected(tmp_path):
    path = tmp_path / "future.db"
    connection = sqlite3.connect(path)
    connection.execute("PRAGMA user_version = 999")
    connection.close()
    with pytest.raises(ValueError, match="newer than supported"):
        TraceStore(path)


def test_database_reopen_and_duplicate_across_sessions(tmp_path):
    path = tmp_path / "traces.db"
    with TraceStore(path) as first:
        assert first.import_spans([span()])["inserted"] == 1
    with TraceStore(path) as second:
        assert second.import_spans([span()])["duplicates"] == 1
        assert second.stats()["span_count"] == 1
