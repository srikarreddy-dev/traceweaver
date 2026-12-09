# Public Python API

Version 1.0.0 defines the following supported import surface:

    from traceweaver import Span, TraceStore, DuplicateSpanConflict, __version__

Other module functions and internal schema details may change between minor releases.

## Span

Span is an immutable normalized record containing trace/span IDs, operation name, nanosecond timestamps, status, kind, optional parent ID and attributes. Use Span.from_dict(mapping) for supported JSON-style fields and span.to_dict() for a JSON-compatible representation with derived duration and failure fields.

## TraceStore

TraceStore(database_path) opens or creates a local SQLite database and supports context-manager use:

    with TraceStore("traces.db") as store:
        result = store.import_spans(spans)
        page, total = store.search_spans(status="error", limit=50, offset=0)
        verification = store.verify()

import_spans(iterable) is atomic. Identical composite identities are counted as duplicates; conflicting data raises DuplicateSpanConflict and rolls back the batch. search_spans and search_traces return (page, total). get_trace(trace_id) returns the trace's spans. iter_spans(batch_size) streams all stored spans. stats() returns counts. verify() checks SQLite integrity, foreign keys and maintained trace aggregates.

Search page size is bounded to 500. Timestamp filters use non-negative integer nanoseconds. See docs/storage.md for the CLI and schema behavior.

## Compatibility

Within the 1.x series, the documented top-level imports and documented method signatures are intended to remain backward compatible. New optional fields and methods may be added. Breaking changes to this public surface require a new major version. Internal SQLite tables are not a direct public API; use TraceStore methods rather than writing SQL against them.
