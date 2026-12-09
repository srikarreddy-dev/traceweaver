from __future__ import annotations

import json
from collections.abc import Iterator
from pathlib import Path

from .models import Span

MAX_JSONL_LINE_BYTES = 1_048_576
MAX_JSONL_RECORDS = 1_000_000


def read_jsonl(path: str | Path) -> Iterator[Span]:
    """Read bounded normalized or OpenTelemetry-like JSONL span records."""
    source = Path(path)
    with source.open("rb") as handle:
        line_number = record_count = 0
        while raw_line := handle.readline(MAX_JSONL_LINE_BYTES + 1):
            line_number += 1
            if len(raw_line) > MAX_JSONL_LINE_BYTES:
                raise ValueError(
                    f"line {line_number} exceeds {MAX_JSONL_LINE_BYTES} bytes")
            try:
                line = raw_line.decode("utf-8")
            except UnicodeDecodeError as error:
                raise ValueError(f"invalid UTF-8 on line {line_number}") from error
            if not line.strip() or line.lstrip().startswith("#"):
                continue
            record_count += 1
            if record_count > MAX_JSONL_RECORDS:
                raise ValueError(f"JSONL exceeds {MAX_JSONL_RECORDS} records")
            try:
                raw = json.loads(line)
                if not isinstance(raw, dict):
                    raise TypeError("each JSONL record must be an object")
                yield Span.from_dict(raw)
            except (json.JSONDecodeError, KeyError, TypeError, ValueError) as error:
                raise ValueError(f"invalid span on line {line_number}: {error}") from error
