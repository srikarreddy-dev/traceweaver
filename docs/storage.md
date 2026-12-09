# Persistent local trace store (v0.8)

TraceWeaver's SQLite store is optional and uses only the Python standard library. It is local-first and does not start a server or upload telemetry.

    traceweaver-store init traces.db
    traceweaver-store import traces.db capture.jsonl
    traceweaver-store stats traces.db
    traceweaver-store traces traces.db --limit 20
    traceweaver-store search traces.db --trace-id-prefix 4bf --limit 50 --offset 0
    traceweaver-store search traces.db --name-prefix agent --status error
    traceweaver-store show traces.db TRACE_ID
    traceweaver-store export traces.db --output restored.jsonl
    traceweaver-store check traces.db

The importer is transactional: a malformed batch or a conflicting duplicate rolls back the whole import. Re-importing identical (trace_id, span_id) records is idempotent; a duplicate identity with different content raises an explicit conflict rather than overwriting existing data. Span IDs are scoped by trace ID. Aggregated trace summaries are maintained on insert.

The schema includes indexes for trace-ID prefix, trace first/last timestamps, trace-ID prefix and trace/start time, operation-name prefix, status, kind, start time and parent lookup. Search supports exact status/kind filters, trace-ID prefix, operation-name prefix, nanosecond time bounds, and limit/offset pagination. Prefix wildcard characters are escaped. Search is deliberately structured; it is not arbitrary full-text search. Offset pagination is convenient for local datasets but deep offsets become slower; keyset pagination is a future improvement.

The database uses SQLite WAL mode, foreign keys, a 10-second busy timeout, schema versioning and a 0600 file mode for newly created databases on POSIX. Keep the database and its WAL/SHM sidecars private. Filesystem permissions, disk encryption and backup policy remain the operator's responsibility. Do not store raw prompts, completions, secrets or personal data unless you have a lawful basis and suitable local controls. The OTLP receiver's allowlist is not a complete privacy guarantee.

The default traceweaver JSONL analysis workflow remains unchanged. Database operations are exposed separately as traceweaver-store. Export creates a new file and refuses to overwrite an existing one. A database schema newer than this installed version is rejected instead of being silently modified.
