"""Transactional, indexed SQLite persistence for normalized spans."""
from __future__ import annotations

import json
import os
import sqlite3
from collections.abc import Iterable, Iterator
from pathlib import Path
from typing import Any, Self

from .models import Span

SCHEMA_VERSION = 1
MAX_SQLITE_INT = (1 << 63) - 1
MAX_PAGE_SIZE = 500
MAX_ATTRIBUTES_BYTES = 65536


class DuplicateSpanConflict(ValueError):
    """A trace/span identity already exists with different content."""


def _validate_page(limit: int, offset: int) -> None:
    if type(limit) is not int or not 1 <= limit <= MAX_PAGE_SIZE:
        raise ValueError(f"limit must be 1..{MAX_PAGE_SIZE}")
    if type(offset) is not int or not 0 <= offset <= MAX_SQLITE_INT:
        raise ValueError("offset must be a non-negative integer")


def _validate_bound(value: int | None, name: str) -> None:
    if value is not None and (type(value) is not int or not 0 <= value <= MAX_SQLITE_INT):
        raise ValueError(f"{name} must be a non-negative SQLite integer")


def _prefix(value: str | None, name: str, max_length: int = 256) -> str | None:
    if value is None:
        return None
    if not isinstance(value, str) or not value or len(value) > max_length:
        raise ValueError(f"{name} must be a non-empty string of at most {max_length} characters")
    return value.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_") + "%"


def _span_values(span: Span) -> tuple:
    for name, value, maximum in (
        ("trace_id", span.trace_id, 256),
        ("span_id", span.span_id, 256),
        ("name", span.name, 256),
        ("status", span.status, 64),
        ("kind", span.kind, 64),
    ):
        if not isinstance(value, str) or not value or len(value) > maximum:
            raise ValueError(f"invalid {name}")
    if span.parent_span_id is not None and (
        not isinstance(span.parent_span_id, str) or not span.parent_span_id
        or len(span.parent_span_id) > 256
    ):
        raise ValueError("invalid parent_span_id")
    for name, value in (("start_ns", span.start_ns), ("end_ns", span.end_ns)):
        if type(value) is not int or not 0 <= value <= MAX_SQLITE_INT:
            raise ValueError(f"{name} must be a non-negative SQLite integer")
    if span.end_ns < span.start_ns:
        raise ValueError("end_ns must be greater than or equal to start_ns")
    if not isinstance(span.attributes, dict):
        raise TypeError("span attributes must be an object")
    attributes = json.dumps(span.attributes, sort_keys=True, separators=(",", ":"),
                            ensure_ascii=True, allow_nan=False)
    if len(attributes.encode("utf-8")) > MAX_ATTRIBUTES_BYTES:
        raise ValueError("span attributes exceed 64 KiB")
    return (span.trace_id, span.span_id, span.parent_span_id, span.name,
            span.start_ns, span.end_ns, span.status, span.kind, attributes)


def _row_to_span(row: sqlite3.Row) -> Span:
    return Span(trace_id=row["trace_id"], span_id=row["span_id"],
                parent_span_id=row["parent_span_id"], name=row["name"],
                start_ns=row["start_ns"], end_ns=row["end_ns"],
                status=row["status"], kind=row["kind"],
                attributes=json.loads(row["attributes_json"]))


class TraceStore:
    """A local SQLite store. One connection per instance; safe to use per thread."""

    def __init__(self, database: str | Path):
        self.database = str(database)
        if self.database != ":memory:":
            path = Path(self.database)
            path.parent.mkdir(parents=True, exist_ok=True)
            existed = path.exists()
        else:
            existed = True
        self._connection = sqlite3.connect(self.database, timeout=10)
        self._connection.row_factory = sqlite3.Row
        self._connection.execute("PRAGMA foreign_keys = ON")
        self._connection.execute("PRAGMA busy_timeout = 10000")
        self._connection.execute("PRAGMA journal_mode = WAL")
        self._connection.execute("PRAGMA synchronous = NORMAL")
        if not existed and self.database != ":memory:":
            os.chmod(self.database, 0o600)
        self._initialize()

    def _initialize(self) -> None:
        version = self._connection.execute("PRAGMA user_version").fetchone()[0]
        if version > SCHEMA_VERSION:
            self.close()
            raise ValueError(f"database schema {version} is newer than supported {SCHEMA_VERSION}")
        if version == 0:
            with self._connection:
                self._connection.execute("""
                    CREATE TABLE traces (
                        trace_id TEXT PRIMARY KEY,
                        first_start_ns INTEGER NOT NULL,
                        last_end_ns INTEGER NOT NULL,
                        span_count INTEGER NOT NULL CHECK(span_count >= 0),
                        error_count INTEGER NOT NULL CHECK(error_count >= 0)
                    )
                """)
                self._connection.execute("""
                    CREATE TABLE spans (
                        trace_id TEXT NOT NULL REFERENCES traces(trace_id) ON DELETE CASCADE,
                        span_id TEXT NOT NULL,
                        parent_span_id TEXT,
                        name TEXT NOT NULL COLLATE NOCASE,
                        start_ns INTEGER NOT NULL CHECK(start_ns >= 0),
                        end_ns INTEGER NOT NULL CHECK(end_ns >= start_ns),
                        status TEXT NOT NULL COLLATE NOCASE,
                        kind TEXT NOT NULL COLLATE NOCASE,
                        attributes_json TEXT NOT NULL,
                        PRIMARY KEY(trace_id, span_id)
                    ) WITHOUT ROWID
                """)
                self._connection.execute(
                    "CREATE INDEX idx_traces_trace_id_prefix ON traces(trace_id COLLATE NOCASE)")
                self._connection.execute(
                    "CREATE INDEX idx_traces_first_start ON traces(first_start_ns, trace_id)")
                self._connection.execute(
                    "CREATE INDEX idx_traces_last_end ON traces(last_end_ns)")
                self._connection.execute(
                    "CREATE INDEX idx_spans_trace_prefix ON spans(trace_id COLLATE NOCASE, start_ns, span_id)")
                self._connection.execute(
                    "CREATE INDEX idx_spans_trace_start ON spans(trace_id, start_ns, span_id)")
                self._connection.execute(
                    "CREATE INDEX idx_spans_name_start ON spans(name COLLATE NOCASE, start_ns)")
                self._connection.execute(
                    "CREATE INDEX idx_spans_status_start ON spans(status COLLATE NOCASE, start_ns)")
                self._connection.execute(
                    "CREATE INDEX idx_spans_kind_start ON spans(kind COLLATE NOCASE, start_ns)")
                self._connection.execute("CREATE INDEX idx_spans_start ON spans(start_ns)")
                self._connection.execute(
                    "CREATE INDEX idx_spans_parent ON spans(trace_id, parent_span_id)")
                self._connection.execute(f"PRAGMA user_version = {SCHEMA_VERSION}")

    def close(self) -> None:
        self._connection.close()

    def __enter__(self) -> Self:
        return self

    def __exit__(self, exc_type, exc, traceback) -> None:
        self.close()

    def import_spans(self, spans: Iterable[Span]) -> dict[str, int]:
        """Atomically import a batch. Exact duplicates are ignored; conflicts roll back."""
        inserted = duplicates = 0
        touched: set[str] = set()
        with self._connection:
            for span in spans:
                values = _span_values(span)
                trace_id, span_id, parent, name, start, end, status, kind, attributes = values
                self._connection.execute(
                    """INSERT OR IGNORE INTO traces
                       (trace_id, first_start_ns, last_end_ns, span_count, error_count)
                       VALUES (?, ?, ?, 0, 0)""",
                    (trace_id, start, end),
                )
                cursor = self._connection.execute(
                    """INSERT OR IGNORE INTO spans
                       (trace_id, span_id, parent_span_id, name, start_ns, end_ns,
                        status, kind, attributes_json)
                       VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                    values,
                )
                if cursor.rowcount == 0:
                    existing = self._connection.execute(
                        """SELECT parent_span_id, name, start_ns, end_ns, status, kind,
                                  attributes_json
                           FROM spans WHERE trace_id = ? AND span_id = ?""",
                        (trace_id, span_id),
                    ).fetchone()
                    expected = (parent, name, start, end, status, kind, attributes)
                    if existing is None or tuple(existing) != expected:
                        raise DuplicateSpanConflict(
                            f"conflicting content for trace {trace_id!r}, span {span_id!r}")
                    duplicates += 1
                    continue
                self._connection.execute(
                    """UPDATE traces SET
                       first_start_ns = MIN(first_start_ns, ?),
                       last_end_ns = MAX(last_end_ns, ?),
                       span_count = span_count + 1,
                       error_count = error_count + ?
                       WHERE trace_id = ?""",
                    (start, end, int(status.lower() in {"error", "failed", "failure"}), trace_id),
                )
                inserted += 1
                touched.add(trace_id)
        return {"inserted": inserted, "duplicates": duplicates,
                "traces_touched": len(touched)}

    def _span_filters(self, *, trace_id_prefix=None, name_prefix=None, status=None,
                      kind=None, since_ns=None, until_ns=None) -> tuple[list[str], list[Any]]:
        _validate_bound(since_ns, "since_ns")
        _validate_bound(until_ns, "until_ns")
        if since_ns is not None and until_ns is not None and since_ns > until_ns:
            raise ValueError("since_ns must not exceed until_ns")
        clauses, values = [], []
        trace_pattern = _prefix(trace_id_prefix, "trace_id_prefix")
        name_pattern = _prefix(name_prefix, "name_prefix")
        if trace_pattern is not None:
            clauses.append("trace_id LIKE ? ESCAPE '\\'")
            values.append(trace_pattern)
        if name_pattern is not None:
            clauses.append("name LIKE ? ESCAPE '\\'")
            values.append(name_pattern)
        for field, value in (("status", status), ("kind", kind)):
            if value is not None:
                if not isinstance(value, str) or not value or len(value) > 64:
                    raise ValueError(f"{field} must be a non-empty string of at most 64 characters")
                clauses.append(f"{field} = ?")
                values.append(value)
        if since_ns is not None:
            clauses.append("start_ns >= ?")
            values.append(since_ns)
        if until_ns is not None:
            clauses.append("start_ns <= ?")
            values.append(until_ns)
        return clauses, values

    def search_spans(self, *, trace_id_prefix=None, name_prefix=None, status=None,
                     kind=None, since_ns=None, until_ns=None, limit=50, offset=0
                     ) -> tuple[list[Span], int]:
        _validate_page(limit, offset)
        clauses, values = self._span_filters(
            trace_id_prefix=trace_id_prefix, name_prefix=name_prefix, status=status,
            kind=kind, since_ns=since_ns, until_ns=until_ns)
        where = " WHERE " + " AND ".join(clauses) if clauses else ""
        total = self._connection.execute(
            "SELECT COUNT(*) FROM spans" + where, values).fetchone()[0]
        rows = self._connection.execute(
            "SELECT * FROM spans" + where +
            " ORDER BY start_ns, trace_id, span_id LIMIT ? OFFSET ?",
            [*values, limit, offset],
        ).fetchall()
        return [_row_to_span(row) for row in rows], total

    def search_traces(self, *, trace_id_prefix=None, since_ns=None, until_ns=None,
                      limit=50, offset=0) -> tuple[list[dict[str, Any]], int]:
        _validate_page(limit, offset)
        _validate_bound(since_ns, "since_ns")
        _validate_bound(until_ns, "until_ns")
        if since_ns is not None and until_ns is not None and since_ns > until_ns:
            raise ValueError("since_ns must not exceed until_ns")
        clauses, values = [], []
        pattern = _prefix(trace_id_prefix, "trace_id_prefix")
        if pattern is not None:
            clauses.append("trace_id LIKE ? ESCAPE '\\'")
            values.append(pattern)
        if since_ns is not None:
            clauses.append("first_start_ns >= ?")
            values.append(since_ns)
        if until_ns is not None:
            clauses.append("last_end_ns <= ?")
            values.append(until_ns)
        where = " WHERE " + " AND ".join(clauses) if clauses else ""
        total = self._connection.execute(
            "SELECT COUNT(*) FROM traces" + where, values).fetchone()[0]
        rows = self._connection.execute(
            "SELECT * FROM traces" + where +
            " ORDER BY first_start_ns, trace_id LIMIT ? OFFSET ?",
            [*values, limit, offset],
        ).fetchall()
        result = [{
            "trace_id": row["trace_id"],
            "first_start_ns": row["first_start_ns"],
            "last_end_ns": row["last_end_ns"],
            "latency_ms": round((row["last_end_ns"] - row["first_start_ns"]) / 1_000_000, 3),
            "span_count": row["span_count"],
            "error_count": row["error_count"],
        } for row in rows]
        return result, total

    def get_trace(self, trace_id: str) -> list[Span]:
        if not isinstance(trace_id, str) or not trace_id or len(trace_id) > 256:
            raise ValueError("invalid trace_id")
        rows = self._connection.execute(
            "SELECT * FROM spans WHERE trace_id = ? ORDER BY start_ns, span_id",
            (trace_id,),
        ).fetchall()
        return [_row_to_span(row) for row in rows]

    def iter_spans(self, batch_size: int = 500) -> Iterator[Span]:
        if type(batch_size) is not int or not 1 <= batch_size <= MAX_PAGE_SIZE:
            raise ValueError(f"batch_size must be 1..{MAX_PAGE_SIZE}")
        cursor = self._connection.execute(
            "SELECT * FROM spans ORDER BY trace_id, start_ns, span_id")
        try:
            while rows := cursor.fetchmany(batch_size):
                for row in rows:
                    yield _row_to_span(row)
        finally:
            cursor.close()

    def stats(self) -> dict[str, int]:
        traces = self._connection.execute("SELECT COUNT(*) FROM traces").fetchone()[0]
        spans = self._connection.execute("SELECT COUNT(*) FROM spans").fetchone()[0]
        errors = self._connection.execute(
            """SELECT COUNT(*) FROM spans
               WHERE lower(status) IN ('error', 'failed', 'failure')""").fetchone()[0]
        return {"schema_version": SCHEMA_VERSION, "trace_count": traces,
                "span_count": spans, "error_span_count": errors}

    def integrity_check(self) -> str:
        rows = self._connection.execute("PRAGMA integrity_check").fetchall()
        result = [row[0] for row in rows]
        return "ok" if result == ["ok"] else "; ".join(result)

    def verify(self) -> dict[str, Any]:
        """Check SQLite pages, foreign keys and maintained trace aggregates."""
        integrity = self.integrity_check()
        foreign_key_violations = len(
            self._connection.execute("PRAGMA foreign_key_check").fetchall())
        mismatches = self._connection.execute(
            """SELECT COUNT(*) FROM (
                 SELECT t.trace_id
                 FROM traces AS t LEFT JOIN spans AS s ON s.trace_id = t.trace_id
                 GROUP BY t.trace_id, t.span_count, t.error_count,
                          t.first_start_ns, t.last_end_ns
                 HAVING t.span_count != COUNT(s.span_id)
                    OR t.error_count != SUM(
                        CASE WHEN lower(s.status) IN ('error', 'failed', 'failure')
                             THEN 1 ELSE 0 END)
                    OR t.first_start_ns != MIN(s.start_ns)
                    OR t.last_end_ns != MAX(s.end_ns)
               )"""
        ).fetchone()[0]
        return {"ok": integrity == "ok" and foreign_key_violations == 0
                and mismatches == 0, "integrity": integrity,
                "foreign_key_violations": foreign_key_violations,
                "aggregate_mismatches": mismatches}
