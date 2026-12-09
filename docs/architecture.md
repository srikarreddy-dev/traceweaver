# Architecture

TraceWeaver is a local-first Python package. The core path has no network client, hosted database or model-provider dependency.

## Data flow

    JSONL file ----------------------+
                                     |
    OTLP/HTTP receiver (loopback) ---+--> Span model
                                     |        |
    Framework adapters -------------+        +--> Analyzer --> Markdown / JSON
                                              |
                                              +--> HTML timeline
                                              |
                                              +--> SQLite TraceStore
                                                        |
                                                        +--> indexed search
                                                        +--> trace summaries
                                                        +--> JSONL export

## Package boundaries

- models.py: immutable normalized Span data model.
- ingest.py and otlp.py: JSONL and OTLP decoding.
- receiver.py: bounded local HTTP endpoint; writes normalized JSONL.
- langgraph_adapter.py and agents_adapter.py: optional framework callbacks/processors.
- analyze.py, report.py and timeline.py: descriptive metrics and offline presentation.
- cost.py: explicit token usage and user-supplied price arithmetic.
- evaluation.py and compare.py: deterministic task grading and regression gates.
- storage.py and store_cli.py: transactional SQLite persistence and search.
- benchmark.py: deterministic synthetic load and query measurements.

## Persistence model

A trace is identified by trace_id. A span is identified by the composite key (trace_id, span_id). Imports run in a transaction: identical duplicates are ignored, while conflicting duplicates or invalid records roll back the complete batch. Trace-level counts and timestamp bounds are updated only for newly inserted spans and are independently checked by TraceStore.verify().

SQLite indexes support trace/time, operation-name prefix, status, kind and parent filters. Search uses bounded limit/offset pagination. Export streams normalized span rows rather than materializing the entire database.

## Operational boundaries

The receiver binds to loopback and accepts bounded, uncompressed requests. It is a development ingestion endpoint, not an authenticated multi-tenant collector. The SQLite database is local and uses WAL mode. Protect the database, WAL/SHM sidecars, captures and generated reports as potentially sensitive files.

Metrics are descriptive. Cost is an estimate based on user-provided prices. Evaluation graders are deterministic string/JSON checks, not semantic model judges. See limitations.md.
