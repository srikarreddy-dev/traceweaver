import json

import pytest

from traceweaver.benchmark import run_benchmark, synthetic_spans


def test_synthetic_generator_is_repeatable_and_parented():
    left = list(synthetic_spans(8, 2))
    right = list(synthetic_spans(8, 2))
    assert left == right
    assert left[2].parent_span_id == left[0].span_id
    assert left[0].kind == "tool"


def test_small_benchmark_verifies_and_keeps_database(tmp_path):
    path = tmp_path / "benchmark.db"
    result = run_benchmark(path, spans=500, traces=25, batch_size=100, repetitions=3)
    assert result["ingest"]["inserted"] == 500
    assert result["exported_spans"] == 500
    assert result["summary"]["trace_count"] == 25
    assert result["verification"]["ok"]
    assert result["database_bytes_including_sidecars"] > 0
    assert result["queries"]["error_status"]["p95_seconds"] >= 0
    assert path.exists()


def test_benchmark_refuses_overwrite_and_invalid_sizes(tmp_path):
    path = tmp_path / "existing.db"
    path.write_text("keep", encoding="utf-8")
    with pytest.raises(FileExistsError):
        run_benchmark(path, spans=10, traces=2)
    for args in ({"spans": 0, "traces": 1}, {"spans": 5, "traces": 6},
                 {"spans": 5, "traces": 1, "batch_size": 0},
                 {"spans": 5, "traces": 1, "repetitions": 0}):
        with pytest.raises(ValueError):
            run_benchmark(None, **args)


def test_temporary_benchmark_cleans_up():
    result = run_benchmark(None, spans=20, traces=2, batch_size=10, repetitions=1)
    assert result["verification"]["ok"]
    assert result["database"] == "temporary (removed after benchmark)"
