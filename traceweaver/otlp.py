"""Normalize OTLP/HTTP JSON and optional binary protobuf trace export requests."""
from __future__ import annotations

import json
import math
import re
from typing import Any

from .models import Span

MAX_SPANS = 5000
MAX_NS = (1 << 64) - 1
KINDS = {"0": "unspecified", "1": "internal", "2": "server", "3": "client",
         "4": "producer", "5": "consumer"}
STATUSES = {"0": "unset", "1": "ok", "2": "error"}
# Explicitly retain only useful scalar metadata by default, never prompt bodies.
SAFE_ATTRIBUTES = frozenset({
    "service.name", "service.version", "gen_ai.operation.name",
    "gen_ai.provider.name", "gen_ai.system", "gen_ai.request.model",
    "gen_ai.response.model", "gen_ai.usage.input_tokens",
    "gen_ai.usage.output_tokens", "gen_ai.tool.name", "tool.name",
    "tool_name", "error.type",
})


def _object(value: Any) -> dict:
    if not isinstance(value, dict):
        raise ValueError("expected object")
    return value


def _array(value: Any) -> list:
    if not isinstance(value, list):
        raise ValueError("expected array")
    return value


def _identifier(value: Any, width: int) -> str:
    if not isinstance(value, str) or not re.fullmatch(
        r"[0-9a-fA-F]{" + str(width) + "}", value
    ) or int(value, 16) == 0:
        raise ValueError("invalid OTLP identifier")
    return value.lower()


def _timestamp(value: Any) -> int:
    if isinstance(value, bool) or not isinstance(value, (str, int)):
        raise ValueError("invalid timestamp")
    if isinstance(value, str) and not re.fullmatch(r"[0-9]{1,20}", value):
        raise ValueError("invalid timestamp")
    number = int(value)
    if not 0 < number <= MAX_NS:
        raise ValueError("timestamp outside uint64 range")
    return number


def _enum(value: Any, mapping: dict[str, str], prefix: str) -> str:
    if isinstance(value, bool):
        raise ValueError("invalid enum")
    key = str(value)
    if key in mapping:
        return mapping[key]
    if key.startswith(prefix) and key[len(prefix):].lower() in mapping.values():
        return key[len(prefix):].lower()
    raise ValueError("invalid OTLP enum")


def _attributes(items: Any) -> dict[str, Any]:
    result = {}
    for item in _array(items):
        item = _object(item)
        key = item.get("key")
        if not isinstance(key, str) or key not in SAFE_ATTRIBUTES:
            continue
        value = _object(item.get("value"))
        if "stringValue" in value and isinstance(value["stringValue"], str):
            result[key] = value["stringValue"][:256]
        elif "intValue" in value:
            number = value["intValue"]
            if isinstance(number, bool) or not isinstance(number, (str, int)):
                raise ValueError("invalid integer attribute")
            if isinstance(number, str) and not re.fullmatch(r"-?[0-9]{1,19}", number):
                raise ValueError("invalid integer attribute")
            number = int(number)
            if not -(1 << 63) <= number < (1 << 63):
                raise ValueError("integer attribute out of range")
            result[key] = number
        elif "boolValue" in value and isinstance(value["boolValue"], bool):
            result[key] = value["boolValue"]
        elif "doubleValue" in value:
            number = value["doubleValue"]
            if isinstance(number, (int, float)) and not isinstance(number, bool):
                if math.isfinite(number):
                    result[key] = number
    return result


def decode_json(document: Any) -> list[Span]:
    """Normalize a whole batch before the caller persists anything."""
    spans = []
    for resource in _array(_object(document).get("resourceSpans", [])):
        resource = _object(resource)
        attrs = _attributes(_object(resource.get("resource", {})).get("attributes", []))
        for scope in _array(resource.get("scopeSpans", [])):
            for raw in _array(_object(scope).get("spans", [])):
                if len(spans) >= MAX_SPANS:
                    raise ValueError("span limit exceeded")
                raw = _object(raw)
                trace_id = _identifier(raw.get("traceId"), 32)
                span_id = _identifier(raw.get("spanId"), 16)
                parent = raw.get("parentSpanId")
                parent = _identifier(parent, 16) if parent else None
                if parent == span_id:
                    raise ValueError("span cannot parent itself")
                start = _timestamp(raw.get("startTimeUnixNano"))
                end = _timestamp(raw.get("endTimeUnixNano"))
                if end < start:
                    raise ValueError("end precedes start")
                name = raw.get("name")
                if not isinstance(name, str) or not name or len(name) > 256:
                    raise ValueError("invalid span name")
                status = _enum(_object(raw.get("status", {})).get("code", 0),
                               STATUSES, "STATUS_CODE_")
                kind = _enum(raw.get("kind", 0), KINDS, "SPAN_KIND_")
                attributes = attrs | _attributes(raw.get("attributes", []))
                spans.append(Span(trace_id=trace_id, span_id=span_id, name=name,
                                  start_ns=start, end_ns=end, status=status,
                                  parent_span_id=parent, kind=kind, attributes=attributes))
    return spans


def decode_payload(body: bytes, media_type: str) -> list[Span]:
    if media_type == "application/json":
        return decode_json(json.loads(body))
    if media_type != "application/x-protobuf":
        raise ValueError("unsupported media type")
    from google.protobuf.json_format import MessageToDict
    from opentelemetry.proto.collector.trace.v1.trace_service_pb2 import (
        ExportTraceServiceRequest,
    )

    request = ExportTraceServiceRequest()
    request.ParseFromString(body)
    # Generic protobuf JSON uses base64 for bytes; OTLP trace identifiers use hex.
    document = MessageToDict(request)
    for resource, raw_resource in zip(request.resource_spans,
                                     document.get("resourceSpans", []), strict=True):
        for scope, raw_scope in zip(resource.scope_spans,
                                    raw_resource.get("scopeSpans", []), strict=True):
            for span, raw_span in zip(scope.spans, raw_scope.get("spans", []), strict=True):
                raw_span["traceId"] = span.trace_id.hex()
                raw_span["spanId"] = span.span_id.hex()
                raw_span["parentSpanId"] = span.parent_span_id.hex()
    return decode_json(document)
