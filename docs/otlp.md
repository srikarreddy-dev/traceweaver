# Local OTLP/HTTP receiver

TraceWeaver listens on 127.0.0.1 only, at POST /v1/traces (default port 4318). JSON OTLP export requests are supported without dependencies. Install the optional otel extra for binary protobuf and the official Python SDK exporter. Compression is not supported; configure the exporter for uncompressed HTTP.

Each batch is validated before writing. The receiver limits a request to 2 MiB and 5,000 spans and uses a 10-second socket timeout. It rejects malformed batches, invalid/all-zero trace or span identifiers, reversed timestamps, unknown enum values and self-parenting spans. It maps resource and span attributes onto a normalized span, retaining a small scalar allowlist; span attributes override resource values. Unknown attributes, events, links, status messages and instrumentation scope metadata are discarded. Span names and retained attributes can still contain sensitive information. Do not send real confidential content. The output must be a new file; on POSIX it is created with mode 0600.

A successful request appends normalized JSONL and flushes the file. A rejected validation batch writes no rows. Disk write errors or process crashes may leave partial output, and transport retries may produce duplicate spans. No deduplication, durable acknowledgement, authentication, TLS, concurrency, persistent database or production resource isolation is provided. Use only trusted local senders in a disposable development environment. A timeout is not a total request deadline.

The receiver accepts only explicit Content-Length, rejects transfer encoding and compressed content, and returns HTTP 200 with an empty protobuf response or {} for JSON. Other statuses include 400, 411, 413, 415 and 503. Protobuf support is optional. This is a subset of OTLP/HTTP, not a conformant collector replacement.

The existing analyzer treats client and RPC spans as likely tools; not every network call is an AI tool. Explicit gen_ai.tool.name is stronger evidence. Trace duration is measured over observed spans, which may not represent a complete trace.
