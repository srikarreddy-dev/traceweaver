# Scope and limitations

TraceWeaver 1.0.0 is a local-first developer toolkit and portfolio project. Its stable version number describes the supported Python import surface and CLI contract; it is not a claim of production-grade managed service reliability.

## Collection and instrumentation

- The OTLP receiver is a loopback-only development endpoint, not an authenticated or multi-tenant collector.
- Only the documented OTLP HTTP request path and supported JSON/protobuf fields are normalized; this is not full OpenTelemetry Collector compatibility.
- Framework adapters capture selected metadata from supported callbacks/processors. Framework-specific retries, resume semantics, incomplete callbacks and unsupported SDK fields may be absent.
- Captures are bounded in memory and can drop spans when their configured limits are reached. They are not crash-atomic durable queues.

## Privacy and security

- Attribute allowlists and selective capture reduce exposure but do not guarantee that every span name or retained attribute is safe.
- Local files and SQLite databases are not encrypted by TraceWeaver. Protect backups, WAL/SHM sidecars, captures and reports using operating-system controls.
- The receiver is not intended to be exposed to a network.
- No security response-time or availability SLA is provided.

## Metrics, cost and evaluation

- Latency and error metrics describe the spans received; missing spans can distort the result.
- Token/cost attribution depends on explicit usage metadata and exact model-price entries supplied by the user. It is an estimate, not a provider invoice.
- Built-in graders perform exact string, substring and canonical JSON comparisons. They do not establish factuality, reasoning quality, safety or semantic task success.
- Regression comparisons require equivalent workloads and are not statistical significance tests.

## Scale and performance

- The synthetic benchmark is hardware/filesystem dependent and is not a production SLO.
- Search uses bounded offset pagination; very deep offsets can become slower.
- SQLite is intended for local single-user workflows. This project does not provide a distributed storage or query service.
