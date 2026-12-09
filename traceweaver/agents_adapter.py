"""Optional OpenAI Agents SDK local tracing processor."""
from __future__ import annotations

from datetime import UTC, datetime

from agents.tracing import TracingProcessor

from .capture import Capture
from .models import Span

EPOCH = datetime(1970, 1, 1, tzinfo=UTC)


def _ns(value: str) -> int:
    stamp = datetime.fromisoformat(value)
    if stamp.tzinfo is None:
        raise ValueError("span timestamp must include timezone")
    delta = stamp - EPOCH
    return ((delta.days * 86400 + delta.seconds) * 1_000_000 + delta.microseconds) * 1000


class AgentsCapture(TracingProcessor):
    """Register as the sole processor for local-only traces in a dedicated process."""

    def __init__(self, capture: Capture):
        self.capture = capture

    def on_trace_start(self, trace):
        pass

    def on_trace_end(self, trace):
        pass

    def on_span_start(self, span):
        pass

    def on_span_end(self, span):
        try:
            start, end = _ns(span.started_at), _ns(span.ended_at)
            if end < start:
                raise ValueError("span end precedes start")
            data = span.span_data
            kind = str(data.type)
            attrs = {"framework": "openai-agents"}
            if kind == "function":
                attrs["tool.name"] = str(getattr(data, "name", "tool"))[:256]
            model = getattr(data, "model", None)
            if isinstance(model, str):
                attrs["gen_ai.request.model"] = model[:256]
            usage = getattr(data, "usage", None)
            if isinstance(usage, dict):
                for source, target in (("input_tokens", "input"), ("output_tokens", "output")):
                    count = usage.get(source)
                    if type(count) is int and count >= 0:
                        attrs[f"gen_ai.usage.{target}_tokens"] = count
            self.capture.add(Span(trace_id=span.trace_id, span_id=span.span_id,
                                  parent_span_id=span.parent_id, name=kind,
                                  start_ns=start, end_ns=end,
                                  kind="tool" if kind == "function" else kind,
                                  status="error" if span.error else "ok", attributes=attrs))
        except (AttributeError, TypeError, ValueError, OverflowError):
            # Never disrupt a framework run because of unsupported trace data.
            self.capture.drop()

    def shutdown(self):
        pass

    def force_flush(self):
        pass
