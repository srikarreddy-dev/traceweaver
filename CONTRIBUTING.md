# Contributing to TraceWeaver

Thanks for helping improve TraceWeaver. Keep contributions small, reproducible and privacy-conscious.

## Development setup

Use Python 3.11 or later:

    git clone https://github.com/srikarreddy-dev/traceweaver.git
    cd traceweaver
    python -m venv .venv
    source .venv/bin/activate
    python -m pip install -e ".[dev,otel,frameworks,browser]"

Core analysis and SQLite storage use the Python standard library. Optional dependency groups are only needed for the relevant integration or browser suite.

## Before opening a pull request

Run:

    ruff check .
    python -m compileall -q traceweaver
    pytest

For storage changes, include tests for duplicate imports, transaction rollback, pagination and database verification. For ingestion changes, include malformed input and resource-boundary tests. For framework adapters, use synthetic traces and do not require live model credentials. Update relevant documentation and CHANGELOG.md.

## Design principles

- Local-first by default; do not add hosted services or telemetry uploads to core workflows.
- Do not introduce paid API calls into tests or examples.
- Avoid capturing prompt/response bodies, secrets or personal data by default.
- Keep optional integrations in optional dependency groups.
- Use parameterized SQL and bounded inputs.
- Preserve existing CLI behavior unless a change is documented.
- Do not weaken CI or disable lint rules to make a change pass.

## Pull request description

Explain the user-visible behavior, design trade-offs, tests run and any limitations. Include synthetic sample output when it helps reviewers. Never include API keys, production telemetry or customer data.

AI-assisted contributions are welcome, but the contributor remains responsible for reviewing generated code, tests, licenses and security implications.
