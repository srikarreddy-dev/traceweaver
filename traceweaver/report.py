from __future__ import annotations

from typing import Any


def markdown_report(result: dict[str, Any]) -> str:
    summary = result["summary"]
    lines = [
        "# TraceWeaver analysis",
        "",
        "## Health summary",
        "",
        "| Metric | Value |",
        "|---|---:|",
        f"| Traces | {summary['trace_count']} |",
        f"| Spans | {summary['span_count']} |",
        f"| Error spans | {summary['error_span_count']} |",
        f"| Error rate | {summary['error_rate']:.1%} |",
        f"| Tool calls | {summary['tool_call_count']} |",
        f"| Failed tool calls | {summary['failed_tool_call_count']} |",
        f"| Tool failure rate | {summary['tool_failure_rate']:.1%} |",
        f"| Trace latency p50 | {_fmt_ms(summary['trace_latency_p50_ms'])} |",
        f"| Trace latency p95 | {_fmt_ms(summary['trace_latency_p95_ms'])} |",
        "",
        "## Slow spans",
        "",
    ]
    if result["slow_spans"]:
        lines.extend(
            f"- `{span['name']}` — {span['duration_ms']:.2f} ms "
            f"(trace `{span['trace_id']}`, span `{span['span_id']}`)"
            for span in result["slow_spans"]
        )
    else:
        lines.append("- No spans exceeded the configured threshold.")
    lines.extend(["", "## Failed spans", ""])
    if result["failed_spans"]:
        lines.extend(
            f"- `{span['name']}` — status `{span['status']}` "
            f"(trace `{span['trace_id']}`)"
            for span in result["failed_spans"]
        )
    else:
        lines.append("- No failed spans detected.")
    lines.append("")
    return "\n".join(lines)


def _fmt_ms(value: float | None) -> str:
    return "n/a" if value is None else f"{value:.2f} ms"
