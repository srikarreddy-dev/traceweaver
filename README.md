# TraceWeaver

> This is an AI-assisted portfolio project. Implemented capabilities and planned work are identified separately below.

**A local-first observability and evaluation toolkit for AI-agent execution traces.**

TraceWeaver ingests JSONL span data, captures optional framework traces, attributes explicitly reported token usage, evaluates deterministic task datasets, compares regressions, and explores traces in an offline HTML waterfall. Its optional SQLite store adds durable local persistence and indexed search without requiring a hosted observability account.

> **Status:** v0.9.0 alpha. Includes bounded JSONL ingestion, local OTLP/HTTP ingestion, optional LangGraph and OpenAI Agents SDK adapters, token/cost attribution, deterministic evaluation, regression comparisons, an offline timeline, SQLite persistence, database verification and reproducible synthetic benchmarks. It does not infer semantic correctness or run model judges.

## Features

- Analyze trace latency, p50/p95, failures, slow spans and tool-call reliability.
- Receive local OTLP/HTTP JSON and optional protobuf exports.
- Capture selected execution metadata from LangGraph and OpenAI Agents SDK.
- Attribute explicit input/output token usage with user-supplied model pricing.
- Run deterministic exact, contains and JSON-equality evaluation datasets.
- Compare baseline/candidate task outcomes and optional trace latency.
- Generate an offline interactive HTML trace timeline.
- Persist spans in SQLite with transactional imports, deduplication, indexed filters and pagination.
- Verify SQLite integrity, foreign keys and trace aggregate consistency.
- Benchmark synthetic ingestion, indexed queries and export locally.
- Run locally; core storage and analysis use the Python standard library.

## Install

Requires Python 3.11+.

    git clone https://github.com/srikarreddy-dev/traceweaver.git
    cd traceweaver
    python -m venv .venv
    source .venv/bin/activate
    python -m pip install -e .

## Persistent storage

See docs/storage.md.

    traceweaver-store init traces.db
    traceweaver-store import traces.db capture.jsonl
    traceweaver-store traces traces.db --limit 20
    traceweaver-store search traces.db --name-prefix agent --status error
    traceweaver-store show traces.db TRACE_ID
    traceweaver-store export traces.db --output restored.jsonl
    traceweaver-store check traces.db

## Reliability and benchmarks

See docs/reliability.md. Verify application-level aggregates and run a reproducible local benchmark:

    traceweaver-store check traces.db
    traceweaver-bench --spans 50000 --traces 1000 --batch-size 1000

The benchmark uses synthetic spans only and does not call model APIs. Specify --database benchmark.db to retain a new database for inspection.

## Live OpenTelemetry ingestion

Install optional SDK support with python -m pip install -e ".[otel]". In separate terminals, run:

    traceweaver-receive --output capture.jsonl
    python examples/otel_demo.py

Stop the receiver with Ctrl+C and analyze or import the resulting capture. See docs/otlp.md.

## Framework adapters

See docs/frameworks.md for LangGraph and OpenAI Agents SDK examples.

## Cost analytics

See docs/cost.md. Prices are user-supplied estimates.

## Evaluation and regression

See docs/evaluation.md and docs/regression.md.

## Trace explorer

Generate an interactive offline timeline:

    traceweaver examples/agent-traces.jsonl --format html --output timeline.html

## Input format

One span per line:

    {"trace_id":"trace-01","span_id":"span-01","name":"agent.run","start_ns":1000000000,"end_ns":1500000000,"status":"ok","kind":"internal","attributes":{}}
    {"trace_id":"trace-01","span_id":"span-02","parent_span_id":"span-01","name":"web_search","start_ns":1100000000,"end_ns":1400000000,"status":"error","kind":"tool","attributes":{"tool.name":"web_search"}}

start_time_unix_nano and end_time_unix_nano are accepted as aliases.

## Development

    python -m pip install -e ".[dev,otel,frameworks,browser]"
    pytest
    ruff check .

## Roadmap

- [x] JSONL ingestion and normalized span model
- [x] Trace health reports and local OTLP receiver
- [x] LangGraph and OpenAI Agents SDK adapters
- [x] Token/cost attribution and deterministic evaluation
- [x] Regression gates and offline HTML timeline
- [x] SQLite persistence, deduplication, indexed search and pagination
- [x] Bounded ingestion, consistency verification and synthetic benchmarks
- [ ] Stable v1.0.0 release

## License

MIT. See LICENSE.
