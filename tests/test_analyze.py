from traceweaver.analyze import analyze_spans
from traceweaver.models import Span


def test_aggregates_trace_health_and_tool_failures():
    spans = [
        Span("t1", "s1", "agent", 0, 100_000_000),
        Span("t1", "s2", "search", 10_000_000, 80_000_000, "error", "s1", "tool", {"tool.name": "search"}),
        Span("t2", "s3", "agent", 0, 200_000_000),
    ]
    result = analyze_spans(spans, slow_ms=50)
    summary = result["summary"]
    assert summary["trace_count"] == 2
    assert summary["span_count"] == 3
    assert summary["error_span_count"] == 1
    assert summary["failed_tool_call_count"] == 1
    assert summary["trace_latency_p95_ms"] == 200.0
    assert len(result["slow_spans"]) == 3


def test_empty_input_is_well_defined():
    result = analyze_spans([])
    assert result["summary"]["trace_count"] == 0
    assert result["summary"]["error_rate"] == 0.0
    assert result["summary"]["trace_latency_p95_ms"] is None
