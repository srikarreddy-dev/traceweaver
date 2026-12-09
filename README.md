# TraceWeaver

> This is an AI-assisted portfolio project. Implemented capabilities and planned work are identified separately below.

**A local-first observability and evaluation toolkit for AI-agent execution traces.**

TraceWeaver ingests JSONL span data, groups spans into traces, and produces a compact health report covering latency, failures, slow operations, and tool-call reliability. It is designed to make agent behavior measurable without requiring a hosted observability account.

> **Status:** v0.7.0 alpha. Normalized JSONL analysis plus a local OTLP/HTTP receiver for JSON and optional protobuf exports. Optional local framework adapters capture selected execution metadata. It does not infer semantic correctness.

## Why this exists

Agent applications are difficult to debug because a single user request can cross model calls, retrieval, tools, retries, and external services. A final answer alone hides where latency or failure occurred. TraceWeaver turns execution spans into inspectable evidence that can support debugging and evaluation.

## Features

- Read one JSON span per line, including normalized and OpenTelemetry-style timestamp fields.
- Group spans into traces and calculate end-to-end trace latency.
- Report p50/p95 trace latency, error rate, tool failure rate, and slow spans.
- Recognize tool spans by kind or common tool-name attributes.
- Emit Markdown reports or machine-readable JSON.
- Run locally with no runtime dependencies.

## Install

Requires Python 3.11+.

```bash
git clone https://github.com/srikarreddy-dev/traceweaver.git
cd traceweaver
python -m venv .venv
source .venv/bin/activate
python -m pip install -e .
```

## Live OpenTelemetry ingestion

Install optional SDK support with `python -m pip install -e ".[otel]"`. In separate terminals, run:

```bash
traceweaver-receive --output capture.jsonl
python examples/otel_demo.py
```

Stop the receiver with Ctrl+C and analyze the resulting capture using `traceweaver capture.jsonl`. See [receiver contract and safety boundaries](docs/otlp.md). The example uses synthetic spans; no model API or credentials are needed.

## Framework adapters

See [LangGraph and OpenAI Agents SDK examples](docs/frameworks.md) for offline capture.

## Cost analytics

Use [offline token and cost attribution](docs/cost.md) with a user-supplied pricing table. Synthetic prices are examples only.

## Evaluation

See [dataset-based offline evaluation](docs/evaluation.md) and synthetic examples. No API keys required.

## Regression gates

Use [baseline/candidate comparisons](docs/regression.md) to catch per-case regressions, aggregate pass-rate drops and optional p95 latency changes.

## Trace explorer

Generate an [interactive offline timeline](docs/timeline.md) with `traceweaver examples/agent-traces.jsonl --format html --output timeline.html`. Open the file locally; no external services required.

See [CHANGELOG](CHANGELOG.md) for version milestones.

## Input format

One span per line:

```json
{"trace_id":"trace-01","span_id":"span-01","name":"agent.run","start_ns":1000000000,"end_ns":1500000000,"status":"ok","kind":"internal","attributes":{}}
{"trace_id":"trace-01","span_id":"span-02","parent_span_id":"span-01","name":"web_search","start_ns":1100000000,"end_ns":1400000000,"status":"error","kind":"tool","attributes":{"tool.name":"web_search"}}
```

`start_time_unix_nano` and `end_time_unix_nano` are accepted as aliases for `start_ns` and `end_ns`.

## Analyze

```bash
traceweaver examples/agent-traces.jsonl --slow-ms 400
traceweaver examples/agent-traces.jsonl --format json --output report.json
```

## Metrics and interpretation

- **Trace latency:** maximum end timestamp minus minimum start timestamp within a trace.
- **Error rate:** failed spans divided by all spans.
- **Tool failure rate:** failed tool-like spans divided by all tool-like spans.
- **p50/p95:** nearest-rank percentiles over trace latency values.
- **Slow spans:** spans whose duration meets or exceeds `--slow-ms`.

These metrics are descriptive. They do not prove that an agent's answer is correct, safe, or useful. Offline task-specific graders are available; semantic judging is outside their scope.

## Roadmap

- [x] JSONL ingestion and normalized span model
- [x] Trace grouping and latency/error aggregation
- [x] Slow-span and tool-failure reports
- [x] Markdown and JSON output
- [x] Local OTLP HTTP receiver and OpenTelemetry SDK example
- [x] Agent framework adapters (LangGraph and OpenAI Agents SDK)
- [x] Explicit token usage and estimated model cost attribution
- [x] Dataset-based deterministic task evaluation
- [x] Evaluation regression gates and descriptive trace comparisons
- [x] Interactive offline HTML trace timeline
- [ ] Persistent storage and indexed trace search
- [ ] Reliability benchmarks and stable portfolio release

## Development

```bash
python -m pip install -e ".[dev,otel,frameworks]"
pytest
ruff check .
```

## License

MIT. See [LICENSE](LICENSE).
