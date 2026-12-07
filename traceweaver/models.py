from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any


@dataclass(frozen=True, slots=True)
class Span:
    trace_id: str
    span_id: str
    name: str
    start_ns: int
    end_ns: int
    status: str = "ok"
    parent_span_id: str | None = None
    kind: str = "internal"
    attributes: dict[str, Any] = field(default_factory=dict)

    @property
    def duration_ms(self) -> float:
        return max(0, self.end_ns - self.start_ns) / 1_000_000

    @property
    def failed(self) -> bool:
        return self.status.lower() in {"error", "failed", "failure"}

    @classmethod
    def from_dict(cls, raw: dict[str, Any]) -> "Span":
        start = raw.get("start_ns", raw.get("start_time_unix_nano"))
        end = raw.get("end_ns", raw.get("end_time_unix_nano"))
        if start is None or end is None:
            raise ValueError("span requires start_ns/end_ns or OpenTelemetry unix-nano timestamps")
        attrs = raw.get("attributes") or {}
        return cls(
            trace_id=str(raw["trace_id"]),
            span_id=str(raw["span_id"]),
            name=str(raw.get("name") or raw.get("operation") or "unnamed"),
            start_ns=int(start),
            end_ns=int(end),
            status=str(raw.get("status", "ok")),
            parent_span_id=(str(raw["parent_span_id"]) if raw.get("parent_span_id") else None),
            kind=str(raw.get("kind", "internal")),
            attributes=dict(attrs),
        )

    def to_dict(self) -> dict[str, Any]:
        result = asdict(self)
        result["duration_ms"] = round(self.duration_ms, 3)
        result["failed"] = self.failed
        return result
