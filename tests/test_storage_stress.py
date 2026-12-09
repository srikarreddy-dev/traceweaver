from traceweaver.benchmark import synthetic_spans
from traceweaver.storage import TraceStore


def test_ten_thousand_span_ingest_dedup_and_pagination(tmp_path):
    path = tmp_path / "stress.db"
    with TraceStore(path) as store:
        first = store.import_spans(synthetic_spans(10_000, 100))
        assert first == {"inserted": 10_000, "duplicates": 0, "traces_touched": 100}
        second = store.import_spans(synthetic_spans(10_000, 100))
        assert second == {"inserted": 0, "duplicates": 10_000, "traces_touched": 0}
        rows, total = store.search_spans(kind="tool", limit=100, offset=100)
        assert total == 2_000
        assert len(rows) == 100
        traces, trace_total = store.search_traces(trace_id_prefix="trace-000000")
        assert trace_total == 100
        assert len(traces) == 50
        assert store.stats()["span_count"] == 10_000
        assert store.verify()["ok"]


def test_verification_detects_aggregate_corruption(tmp_path):
    with TraceStore(tmp_path / "corrupt.db") as store:
        store.import_spans(synthetic_spans(10, 2))
        store._connection.execute(
            "UPDATE traces SET error_count = error_count + 1 WHERE trace_id = ?",
            ("trace-00000000",),
        )
        store._connection.commit()
        result = store.verify()
        assert result["integrity"] == "ok"
        assert result["foreign_key_violations"] == 0
        assert result["aggregate_mismatches"] == 1
        assert not result["ok"]
