import json

import pytest

import traceweaver.ingest as ingest


def record(identity="s"):
    return json.dumps({"trace_id": "t", "span_id": identity, "name": "test",
                       "start_ns": 1, "end_ns": 2}) + "\n"


def test_jsonl_line_byte_limit(tmp_path):
    path = tmp_path / "large.jsonl"
    path.write_bytes(b" " * (ingest.MAX_JSONL_LINE_BYTES + 1))
    with pytest.raises(ValueError, match="exceeds"):
        list(ingest.read_jsonl(path))


def test_jsonl_record_count_limit(tmp_path, monkeypatch):
    path = tmp_path / "records.jsonl"
    path.write_text(record("one") + record("two"), encoding="utf-8")
    monkeypatch.setattr(ingest, "MAX_JSONL_RECORDS", 1)
    iterator = ingest.read_jsonl(path)
    assert next(iterator).span_id == "one"
    with pytest.raises(ValueError, match="exceeds"):
        next(iterator)


def test_invalid_utf8_is_reported_with_line_number(tmp_path):
    path = tmp_path / "invalid.jsonl"
    path.write_bytes(b'{"trace_id":"t","span_id":"a","start_ns":1,"end_ns":2}\n\xff\n')
    with pytest.raises(ValueError, match="UTF-8 on line 2"):
        list(ingest.read_jsonl(path))
