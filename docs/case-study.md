# TraceWeaver — engineering case study

This AI-assisted portfolio project demonstrates local-first observability and deterministic regression testing for agent workflows. It is not a production deployment of the trace collector.

## Problem and design

Agent systems cross several layers: model calls, retrieval, tool execution and application orchestration. A final answer does not reveal where time went or which operation failed. TraceWeaver normalizes selected execution metadata into spans, groups spans by trace identity, and exposes health metrics and an offline execution waterfall. Framework adapters and OTLP/HTTP ingestion are optional; the core uses the Python standard library.

SQLite was chosen for local persistence rather than a hosted database. Composite trace/span identity makes exact duplicate imports idempotent, while conflicting content causes an atomic batch rollback. Indexes support bounded prefix, status, kind and time filters. WAL and database verification provide a useful local reliability baseline without implying distributed durability.

Evaluation deliberately uses reproducible exact, substring and canonical JSON checks. Case-level comparison catches regressions even when aggregate improvements might hide them. It cannot establish semantic correctness or factuality.

## Demonstration

Build the static site using only the checked-in synthetic fixtures:

    python -m pip install -e .
    python scripts/build_demo.py --output demo-output --spans 50000

Open demo-output/index.html. The trace explorer is the actual generated TraceWeaver timeline; the summary, evaluation comparison and benchmark are computed by the Python modules. No browser-side model calls or user uploads. Select trace-002, filter errors, inspect the failed CRM lookup, then review the intentionally failing citation regression.

The Portfolio demo GitHub Actions workflow builds the site, runs Chromium checks and uploads the static output. The raw benchmark JSON includes environment, run ID, commit, UTC generation time, query timings and correctness checks. Timings vary with hardware, filesystem, cache and runner load. They are observations, not a throughput guarantee.

## Interview discussion

Be ready to explain span versus trace identity, integer nanosecond timestamps, duplicate conflict policy, why index order matters, why a WAL database still needs backups, how incomplete telemetry biases metrics, and why a deterministic evaluation gate is not a semantic judge. Re-run the demo and experiment with the code before presenting it as personal knowledge. See architecture.md and limitations.md for boundaries.
