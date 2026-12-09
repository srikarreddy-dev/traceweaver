# Changelog

## 1.0.0
- First stable public API: Span, TraceStore, DuplicateSpanConflict and __version__.
- Documented architecture, compatibility, security, limitations, contribution and release processes.
- Published package metadata and release-validation workflow.
- Consolidated v0.1–v0.9 functionality: OTLP ingestion, framework adapters, cost attribution, deterministic evaluation, regression comparison, offline timeline, SQLite persistence, bounded ingestion and synthetic benchmarks.

## 0.9.0
- Bounded JSONL ingestion, SQLite aggregate/foreign-key verification, reproducible synthetic benchmark, 10k-span stress tests and Python 3.11–3.13 CI matrix.
## 0.8.0
- Transactional SQLite persistence, duplicate detection, indexed filters, pagination and JSONL export.
## 0.7.0
- Self-contained interactive HTML trace waterfall, filters and span detail inspection.
## 0.6.0
- Paired evaluation comparison, per-case and pass-rate gates, optional p95 latency gate.
## 0.5.0
- Offline deterministic graders, missing-case handling and dataset fingerprints.
## 0.4.0
- Explicit token accounting and user-configured estimated cost by trace/model.
## 0.3.0
- Optional LangGraph runnable callbacks and OpenAI Agents SDK tracing processor, bounded local capture.
## 0.2.0
- Local OTLP/HTTP JSON and protobuf receiver, SDK integration.
## 0.1.0
- JSONL normalization and trace health reports.
