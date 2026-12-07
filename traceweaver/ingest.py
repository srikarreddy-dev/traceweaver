from __future__ import annotations

import json
from pathlib import Path
from collections.abc import Iterator

from .models import Span


def read_jsonl(path: str | Path) -> Iterator[Span]:
    """Read one normalized span or OpenTelemetry-like span object per line."""
    source = Path(path)
    with source.open("r", encoding="utf-8") as handle:
        for line_number, line in enumerate(handle, start=1):
            if not line.strip() or line.lstrip().startswith("#"):
                continue
            try:
                raw = json.loads(line)
                if not isinstance(raw, dict):
                    raise ValueError("each JSONL record must be an object")
                yield Span.from_dict(raw)
            except (json.JSONDecodeError, KeyError, TypeError, ValueError) as error:
                raise ValueError(f"invalid span on line {line_number}: {error}") from error
