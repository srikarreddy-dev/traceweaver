# TraceWeaver

[Product guide and edition roadmap](docs/product-guide.md) — current features, usage, limits and planned commercial tiers.

[![CI](https://github.com/srikarreddy-dev/traceweaver/actions/workflows/ci.yml/badge.svg)](https://github.com/srikarreddy-dev/traceweaver/actions/workflows/ci.yml)
[![Python](https://img.shields.io/badge/python-3.11%2B-blue)](https://www.python.org/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

**Local-first observability, evaluation and regression testing for AI-agent execution traces.**

TraceWeaver captures and analyzes execution spans from agent systems, estimates model usage costs from explicit token metadata, evaluates deterministic task datasets, compares regressions, and explores traces in an offline timeline. An optional SQLite store provides persistent local search without a hosted observability service.

> AI-assisted portfolio project. The demo uses synthetic fixtures, not production telemetry.

## Interactive portfolio demo

[Open the verified public static demo](https://traceweaver-demo.vercel.app/). The site is a synthetic snapshot, not a hosted trace collector.

[Engineering case study and reproducible demo](docs/case-study.md). Build the static site with `python scripts/build_demo.py --output demo-output --spans 50000` after installation. The [Portfolio demo workflow](https://github.com/srikarreddy-dev/traceweaver/actions/workflows/demo.yml) generates measured benchmark evidence and verifies the browser interface.

## What it does

- **Ingest:** normalized JSONL or a loopback-only OTLP/HTTP receiver (JSON and optional protobuf).
- **Instrument:** optional LangGraph and OpenAI Agents SDK adapters that capture selected execution metadata.
- **Analyze:** trace latency, p50/p95, error rates, slow spans and tool-call reliability.
- **Attribute cost:** aggregate explicitly reported input/output tokens using a pricing table you provide.
- **Evaluate:** deterministic exact, contains and JSON-equality graders for your own task datasets.
- **Compare:** detect per-case regressions and pass-rate or trace-latency changes.
- **Explore:** generate a self-contained HTML waterfall with search and error filters.
- **Persist:** store, deduplicate, search, paginate and export spans with SQLite.
- **Verify and benchmark:** check database integrity and run deterministic synthetic workloads.

TraceWeaver is designed for local development and portfolio demonstrations. It is not a hosted observability platform, a complete production collector, or an LLM-as-judge evaluation system.

## Quick start

Requires Python 3.11 or later.

    git clone https://github.com/srikarreddy-dev/traceweaver.git
    cd traceweaver
    python -m venv .venv
    source .venv/bin/activate
    python -m pip install -e .

Analyze the included synthetic trace:

    traceweaver examples/agent-traces.jsonl

Create a local SQLite database and import spans:

    traceweaver-store init traces.db
    traceweaver-store import traces.db examples/agent-traces.jsonl
    traceweaver-store traces traces.db --limit 20
    traceweaver-store search traces.db --name-prefix agent --status error
    traceweaver-store check traces.db

Create an offline timeline:

    traceweaver examples/agent-traces.jsonl --format html --output timeline.html

Run the synthetic performance benchmark:

    traceweaver-bench --spans 50000 --traces 1000 --batch-size 1000

See the documentation below for optional integrations and precise behavior.

## Optional integrations

Install only what the project you're instrumenting needs:

    python -m pip install -e ".[otel]"
    python -m pip install -e ".[frameworks]"
    python -m pip install -e ".[browser]"

- OTLP receiver: docs/otlp.md
- LangGraph and OpenAI Agents SDK adapters: docs/frameworks.md
- Token and estimated cost attribution: docs/cost.md
- Deterministic dataset evaluation: docs/evaluation.md
- Baseline/candidate regression gates: docs/regression.md
- Interactive trace timeline: docs/timeline.md
- SQLite persistence and indexed search: docs/storage.md
- Reliability checks and benchmarks: docs/reliability.md

## Architecture and release

See docs/architecture.md for the component map and docs/release.md for the manual release checklist.

## Python API

The supported import surface is:

    from traceweaver import Span, TraceStore, DuplicateSpanConflict, __version__

See docs/api.md for the compatibility policy and usage.

## Security and privacy

All core analysis and storage runs locally. The receiver binds only to 127.0.0.1. The framework adapters capture selected metadata rather than prompt/response bodies. These controls do not make arbitrary span names or attributes safe: review telemetry before storing it, protect database and capture files, and do not commit credentials or real customer data.

See SECURITY.md and docs/limitations.md. Report suspected vulnerabilities privately; do not publish exploit details in an issue.

## Development

    python -m pip install -e ".[dev,otel,frameworks,browser]"
    ruff check .
    python -m compileall -q traceweaver
    pytest

The CI suite runs on Python 3.11, 3.12 and 3.13, builds and installs the wheel, and separately verifies the Chromium timeline. See CONTRIBUTING.md.

## Project status

Version 1.0.0 defines the first supported public Python import surface and CLI set. It does not imply a managed service, a production SLA, complete OTLP coverage or semantic correctness evaluation. See docs/limitations.md for explicit boundaries. Contributions are welcome; see CONTRIBUTING.md.

## License

MIT. See LICENSE.
