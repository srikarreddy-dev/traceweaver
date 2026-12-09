# Interactive offline timeline (v0.7)

    traceweaver examples/agent-traces.jsonl --format html --output timeline.html

Open timeline.html in a modern browser. Choose a trace, filter operation names or IDs, show errors only, and click a span to inspect its IDs, parent relationship, duration and relative offset. Nesting is inferred from observed parent IDs; missing parents, cycles, capped depth and duplicate IDs are explicitly identified. Offsets are computed from integer nanosecond timestamps in Python to avoid JavaScript timestamp precision loss. The display is bounded to 10,000 spans.

The HTML uses no external JavaScript, fonts or network resources. It embeds only selected span metadata, not full attributes. Untrusted strings are encoded as JSON, with HTML-significant characters escaped, and displayed using DOM textContent, not innerHTML. The UI does not analyze critical paths, infer causality or guarantee complete traces. Span names/IDs may contain sensitive information; keep captures and generated HTML local. The browser test checks filtering, detail selection and inert handling of hostile span text.
