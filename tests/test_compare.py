import json

import pytest

from traceweaver.compare import compare, compare_traces, main
from traceweaver.evaluation import evaluate
from traceweaver.models import Span

CASES = [{"id": key, "grader": "exact", "expected": "ok"} for key in ("a", "b")]


def reports():
    baseline = evaluate(CASES, [{"id": "a", "actual": "ok"}, {"id": "b", "actual": "bad"}])
    candidate = evaluate(CASES, [{"id": "b", "actual": "ok"}])
    return baseline, candidate


def test_equal_rate_still_detects_case_regression():
    baseline, candidate = reports()
    result = compare(baseline, candidate)
    assert result["pass_rate_delta"] == 0
    assert result["regressions"] == ["a"]
    assert result["improvements"] == ["b"]
    assert not result["passed"]
    assert compare(baseline, candidate, max_regressions=1)["passed"]


def test_different_contract_rejected():
    baseline, _ = reports()
    changed = evaluate([{**CASES[0], "expected": "new"}, CASES[1]], [])
    with pytest.raises(ValueError, match="same grading contract"):
        compare(baseline, changed)


def test_trace_deltas():
    report = compare_traces([Span("a", "s", "run", 1, 1000001)],
                            [Span("b", "s", "run", 1, 3000001, status="error")])
    assert report["delta"]["trace_latency_p95_ms"] == 2
    assert report["delta"]["error_rate"] == 1


def test_cli_failure_writes_report(tmp_path):
    baseline, candidate = reports()
    a, b, out = (tmp_path / name for name in ("a.json", "b.json", "out.json"))
    a.write_text(json.dumps(baseline), encoding="utf-8")
    b.write_text(json.dumps(candidate), encoding="utf-8")
    assert main([str(a), str(b), "--output", str(out)]) == 1
    assert json.loads(out.read_text(encoding="utf-8"))["regressions"] == ["a"]
