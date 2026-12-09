"use strict";
const demo = window.TRACEWEAVER_DEMO;
const set = (id, value) => { document.getElementById(id).textContent = value; };
const fmt = new Intl.NumberFormat("en-US", {maximumFractionDigits: 1});
const percent = value => fmt.format(value * 100) + "%";
const ms = value => fmt.format(value) + " ms";
const s = demo.summary, c = demo.comparison, b = demo.benchmark;
set("version", "v" + demo.version);
set("traces", fmt.format(s.trace_count));
set("spans", fmt.format(s.span_count));
set("p95", s.trace_latency_p95_ms === null ? "N/A" : ms(s.trace_latency_p95_ms));
set("errors", percent(s.error_rate));
set("baseline", percent(c.baseline.pass_rate));
set("candidate", percent(c.candidate.pass_rate));
set("gate", c.passed ? "PASS · Regression gate" : "FAIL · Regression blocked");
document.getElementById("gate").classList.add(c.passed ? "good" : "bad");
set("regression", "Regressed cases: " + (c.regressions.join(", ") || "none"));
set("bench-count", fmt.format(b.ingest.inserted) + " / " + fmt.format(b.exported_spans));
set("bench-rate", b.ingest.spans_per_second === null ? "N/A" : fmt.format(b.ingest.spans_per_second) + " spans/s");
set("bench-query", ms(b.queries.error_status.p95_seconds * 1000));
set("bench-size", fmt.format(b.database_bytes_including_sidecars / 1048576) + " MiB");
set("bench-check", b.verification.ok ? "PASS" : "FAIL");
document.getElementById("bench-check").classList.add(b.verification.ok ? "good" : "bad");
set("bench-env", "Python " + b.environment.python + " · SQLite " + b.environment.sqlite +
    " · " + (b.provenance.cpu_model || b.environment.platform) + " · " +
    (b.provenance.logical_cpus || "unknown") + " logical CPUs");
set("bench-time", b.provenance.generated_utc + " · " + b.provenance.commit.slice(0, 12));
if (/^[0-9]+$/.test(b.provenance.workflow_run)) {
    document.getElementById("ci-run").href =
        "https://github.com/srikarreddy-dev/traceweaver/actions/runs/" + b.provenance.workflow_run;
}
