import json
from pathlib import Path

import pytest

from traceweaver.ingest import read_jsonl


def test_reads_normalized_jsonl(tmp_path: Path):
    source = tmp_path / "spans.jsonl"
    source.write_text(json.dumps({
        "trace_id": "t1", "span_id": "s1", "name": "agent.run",
        "start_ns": 1, "end_ns": 2,
    }) + "\n", encoding="utf-8")
    spans = list(read_jsonl(source))
    assert spans[0].name == "agent.run"


def test_reports_bad_line_number(tmp_path: Path):
    source = tmp_path / "bad.jsonl"
    source.write_text("not-json\n", encoding="utf-8")
    with pytest.raises(ValueError, match="line 1"):
        list(read_jsonl(source))
