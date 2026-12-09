# Reliability and performance (v0.9)

## Bounded JSONL input

The JSONL reader limits individual records to 1 MiB and each input stream to 1,000,000 nonblank, noncomment records. UTF-8 decoding errors include the source line. The SQLite store independently limits attributes to 64 KiB and numeric timestamps to the signed 64-bit range supported by SQLite INTEGER.

## Database verification

Run:

    traceweaver-store check traces.db

Verification checks SQLite page integrity, foreign-key constraints, and whether maintained per-trace span/error counts and timestamp bounds agree with the underlying span rows. A clean SQLite integrity_check alone is not enough to detect application-level aggregate drift.

## Reproducible synthetic benchmark

Run a temporary benchmark (database removed after the report):

    traceweaver-bench --spans 50000 --traces 1000 --batch-size 1000 --repetitions 5

Retain the generated database for inspection:

    traceweaver-bench --spans 100000 --traces 2000 --database benchmark.db
    traceweaver-store check benchmark.db
    traceweaver-store stats benchmark.db

The benchmark reports the Python/SQLite/platform versions, synthetic ingest throughput, query p50/p95, SQLite query plans, export count, database and sidecar bytes, and verification. It never contacts model providers and uses deterministic synthetic spans. Results are not comparable across unlike hardware, filesystems, power settings or SQLite builds; they are not production SLOs. The benchmark refuses to overwrite an existing database.

## CI and stress coverage

The test workflow runs on Python 3.11, 3.12 and 3.13, including a 10,000-span SQLite stress/deduplication test. A separate packaging job builds a wheel and checks the installed command entry points. Chromium timeline tests remain a separate browser job. The benchmark itself is exercised with a small deterministic workload in normal CI.
