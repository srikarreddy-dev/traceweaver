import json
from dataclasses import asdict
from threading import Thread
from urllib.error import HTTPError
from urllib.request import Request, urlopen

import pytest

from traceweaver.analyze import analyze_spans
from traceweaver.ingest import read_jsonl
from traceweaver.otlp import decode_json
from traceweaver.receiver import MAX_BYTES, Receiver


def batch():
    return {"resourceSpans": [{"resource": {"attributes": [
        {"key": "service.name", "value": {"stringValue": "agent-demo"}},
    ]}, "scopeSpans": [{"spans": [{
        "traceId": "a" * 32, "spanId": "b" * 16, "name": "tool.search",
        "startTimeUnixNano": "1000000000", "endTimeUnixNano": "1300000000",
        "kind": 3, "status": {"code": 2},
        "attributes": [
            {"key": "gen_ai.tool.name", "value": {"stringValue": "search"}},
            {"key": "gen_ai.usage.input_tokens", "value": {"intValue": "42"}},
            {"key": "prompt", "value": {"stringValue": "private text"}},
        ],
    }]}]}]}


def test_normalize():
    span = decode_json(batch())[0]
    assert span.failed and span.duration_ms == 300
    assert span.attributes == {"service.name": "agent-demo", "gen_ai.tool.name": "search",
                               "gen_ai.usage.input_tokens": 42}
    assert analyze_spans([span])["summary"]["failed_tool_call_count"] == 1


@pytest.mark.parametrize("field,value", [
    ("traceId", "0" * 32), ("spanId", "bad"), ("endTimeUnixNano", "1"),
    ("startTimeUnixNano", True), ("kind", 99), ("parentSpanId", "b" * 16),
])
def test_reject_invalid(field, value):
    data = batch()
    data["resourceSpans"][0]["scopeSpans"][0]["spans"][0][field] = value
    with pytest.raises((TypeError, ValueError)):
        decode_json(data)


@pytest.fixture
def server(tmp_path):
    path = tmp_path / "capture.jsonl"
    with path.open("wb") as output, Receiver(("127.0.0.1", 0), output) as receiver:
        thread = Thread(target=receiver.serve_forever, daemon=True)
        thread.start()
        try:
            yield f"http://127.0.0.1:{receiver.server_port}/v1/traces", path
        finally:
            receiver.shutdown()
            thread.join(timeout=5)


def post(url, body, media="application/json"):
    with urlopen(Request(url, data=body, headers={"Content-Type": media}), timeout=5) as response:
        return response.status, response.read()


def test_http_roundtrip_and_invalid_batch(server):
    url, path = server
    payload = batch()
    assert post(url, json.dumps(payload).encode()) == (200, b"{}")
    spans = list(read_jsonl(path))
    assert [asdict(span) for span in spans] == [asdict(decode_json(payload)[0])]
    bad = batch()
    raw = bad["resourceSpans"][0]["scopeSpans"][0]["spans"]
    raw.append({"name": "bad"})
    with pytest.raises(HTTPError) as error:
        post(url, json.dumps(bad).encode())
    assert error.value.code == 400
    assert len(list(read_jsonl(path))) == 1


def test_http_limits(server):
    url, path = server
    with pytest.raises(HTTPError) as error:
        post(url, b"x", "text/plain")
    assert error.value.code == 415
    # Declare an oversize request without transmitting its body.
    import http.client
    from urllib.parse import urlsplit
    parts = urlsplit(url)
    conn = http.client.HTTPConnection(parts.hostname, parts.port, timeout=5)
    try:
        conn.request("POST", parts.path, b"", {"Content-Type": "application/json",
                     "Content-Length": str(MAX_BYTES + 1)})
        assert conn.getresponse().status == 413
    finally:
        conn.close()
    assert path.read_bytes() == b""


def test_real_sdk_export(server):
    from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
    from opentelemetry.sdk.trace import TracerProvider
    from opentelemetry.sdk.trace.export import SimpleSpanProcessor
    from opentelemetry.trace import Status, StatusCode

    url, path = server
    provider = TracerProvider()
    provider.add_span_processor(SimpleSpanProcessor(OTLPSpanExporter(endpoint=url)))
    tracer = provider.get_tracer("test")
    try:
        with tracer.start_as_current_span("agent") as root:
            with tracer.start_as_current_span("tool") as child:
                child.set_attribute("gen_ai.tool.name", "lookup")
                child.set_status(Status(StatusCode.ERROR))
            root_id = format(root.get_span_context().span_id, "016x")
    finally:
        provider.shutdown()
    spans = {span.name: span for span in read_jsonl(path)}
    assert set(spans) == {"agent", "tool"}
    assert spans["tool"].parent_span_id == root_id
    assert spans["tool"].trace_id == spans["agent"].trace_id
    assert spans["tool"].failed
