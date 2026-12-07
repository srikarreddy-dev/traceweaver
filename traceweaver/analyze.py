from __future__ import annotations

from collections import defaultdict
from math import ceil
from typing import Any

from .models import Span


def _percentile(values: list[float], percentile: float) -> float | None:
    if not values:
        return None
    ordered = sorted(values)
    index = max(0, min(len(ordered) - 1, ceil(percentile * len(ordered)) - 1))
    return round(ordered[index], 3)


def analyze_spans(spans: list[Span], slow_ms: float = 500.0) -> dict[str, Any]:
    """Aggregate trace health, slow operations, and likely tool-call failures."""
    if slow_ms < 0:
        raise ValueError("slow_ms must be non-negative")

    by_trace: dict[str, list[Span]] = defaultdict(list)
    for span in spans:
        by_trace[span.trace_id].append(span)

    trace_latencies: list[float] = []
    trace_rows: list[dict[str, Any]] = []
    for trace_id, members in sorted(by_trace.items()):
        start = min(item.start_ns for item in members)
        end = max(item.end_ns for item in members)
        latency = max(0, end - start) / 1_000_000
        trace_latencies.append(latency)
        failures = [item for item in members if item.failed]
        tool_spans = [item for item in members if _is_tool_span(item)]
        trace_rows.append({
            "trace_id": trace_id,
            "latency_ms": round(latency, 3),
            "span_count": len(members),
            "error_count": len(failures),
            "tool_call_count": len(tool_spans),
            "failed_tool_calls": sum(item.failed for item in tool_spans),
        })

    tool_spans = [span for span in spans if _is_tool_span(span)]
    failed = [span for span in spans if span.failed]
    slow = [span for span in spans if span.duration_ms >= slow_ms]
    tool_failures = [span for span in tool_spans if span.failed]

    return {
        "summary": {
            "trace_count": len(by_trace),
            "span_count": len(spans),
            "error_span_count": len(failed),
            "error_rate": round(len(failed) / len(spans), 4) if spans else 0.0,
            "tool_call_count": len(tool_spans),
            "failed_tool_call_count": len(tool_failures),
            "tool_failure_rate": round(len(tool_failures) / len(tool_spans), 4) if tool_spans else 0.0,
            "trace_latency_p50_ms": _percentile(trace_latencies, 0.50),
            "trace_latency_p95_ms": _percentile(trace_latencies, 0.95),
            "slow_threshold_ms": slow_ms,
        },
        "traces": trace_rows,
        "slow_spans": [item.to_dict() for item in sorted(slow, key=lambda item: item.duration_ms, reverse=True)],
        "failed_spans": [item.to_dict() for item in failed],
    }


def _is_tool_span(span: Span) -> bool:
    if span.kind.lower() in {"tool", "client", "rpc"}:
        return True
    return any(key in span.attributes for key in ("tool.name", "gen_ai.tool.name", "tool_name"))
