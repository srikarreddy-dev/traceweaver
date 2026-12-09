"""Bounded in-process capture shared by optional framework adapters."""
from __future__ import annotations

import json
from dataclasses import asdict
from pathlib import Path
from threading import Lock

from .models import Span


class Capture:
    def __init__(self, limit: int = 10000):
        if not 1 <= limit <= 100000:
            raise ValueError("capture limit must be 1..100000")
        self.limit = limit
        self._lock = Lock()
        self._spans: list[Span] = []
        self._dropped = 0

    def add(self, span: Span) -> None:
        with self._lock:
            if len(self._spans) >= self.limit:
                self._dropped += 1
            else:
                self._spans.append(span)

    def drop(self) -> None:
        with self._lock:
            self._dropped += 1

    @property
    def dropped(self) -> int:
        with self._lock:
            return self._dropped

    def snapshot(self) -> list[Span]:
        with self._lock:
            return list(self._spans)

    def write_jsonl(self, path: str | Path) -> None:
        # Exclusive creation avoids silently overwriting existing captures.
        with Path(path).open("x", encoding="utf-8") as handle:
            handle.writelines(json.dumps(asdict(span), allow_nan=False) + "\n"
                              for span in self.snapshot())
