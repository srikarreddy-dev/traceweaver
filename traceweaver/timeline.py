"""Self-contained offline trace timeline, with no external scripts or resources."""
from __future__ import annotations

import json
from collections import defaultdict

from .models import Span

MAX_TIMELINE_SPANS = 10000


def timeline_data(spans: list[Span]) -> list[dict]:
    if len(spans) > MAX_TIMELINE_SPANS:
        raise ValueError("timeline supports at most 10,000 spans")
    by_trace = defaultdict(list)
    for span in spans:
        if span.start_ns < 0 or span.end_ns < span.start_ns:
            raise ValueError("invalid span interval")
        by_trace[span.trace_id].append(span)
    traces = []
    for trace_id, members in sorted(by_trace.items()):
        start = min(span.start_ns for span in members)
        end = max(span.end_ns for span in members)
        parents = {}
        duplicates = 0
        for span in members:
            if span.span_id in parents:
                duplicates += 1
            parents[span.span_id] = span.parent_span_id
        rows = []
        for span in sorted(members, key=lambda s: (s.start_ns, -s.end_ns, s.span_id)):
            depth, parent = 0, span.parent_span_id
            visited = {span.span_id}
            relation = "root" if parent is None else "linked"
            while parent is not None:
                if parent in visited:
                    relation = "cycle"
                    break
                if parent not in parents:
                    relation = "missing parent"
                    break
                visited.add(parent)
                depth += 1
                if depth >= 20:
                    relation = "depth capped"
                    break
                parent = parents[parent]
            rows.append({"id": span.span_id[:256], "parent_id": (
                span.parent_span_id[:256] if span.parent_span_id else None),
                "name": span.name[:256], "kind": span.kind[:64], "failed": span.failed,
                "offset_ms": (span.start_ns - start) / 1000000,
                "duration_ms": span.duration_ms, "depth": depth, "relation": relation})
        traces.append({"id": trace_id[:256], "duration_ms": (end - start) / 1000000,
                       "errors": sum(span.failed for span in members), "duplicates": duplicates,
                       "spans": rows})
    return traces


def render_timeline(spans: list[Span]) -> str:
    data = json.dumps(timeline_data(spans), ensure_ascii=True, allow_nan=False)
    # The JSON script block is inert, but HTML still recognizes a literal closing tag.
    safe_data = data.replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026")
    return TEMPLATE.replace("__TRACE_DATA__", safe_data)


TEMPLATE = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'">
<title>TraceWeaver | Trace explorer</title>
<style>
:root{color-scheme:dark;--bg:#101722;--panel:#182334;--border:#344359;--text:#e6eef8;--muted:#a8b9ce;--accent:#74c7ff;--error:#ff9696}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--text);font:15px system-ui,sans-serif}
main{max-width:1180px;margin:auto;padding:28px 20px}h1{font-size:26px;margin:0 0 8px}
p,.muted{color:var(--muted)}.metrics{display:flex;gap:12px;flex-wrap:wrap;margin:22px 0}
.metric{background:var(--panel);border:1px solid var(--border);border-radius:8px;padding:14px;min-width:140px;flex:1}
.metric strong{display:block;font-size:24px;margin-top:5px}.controls{display:flex;gap:14px;align-items:end;flex-wrap:wrap}
label{display:grid;gap:5px;color:var(--muted)}input,select,button{font:inherit;color:var(--text);background:var(--panel);border:1px solid var(--border);border-radius:6px;padding:9px;max-width:100%}
select{width:270px}input[type=search]{width:230px}label.check{display:flex;align-items:center;padding-bottom:10px}
.table{margin-top:16px;border:1px solid var(--border);border-radius:8px;overflow:auto}
.row{display:grid;grid-template-columns:minmax(190px,1fr) minmax(220px,2fr) 95px 85px;gap:12px;align-items:center;min-width:640px;padding:10px 12px;border-bottom:1px solid var(--border)}
.row:last-child{border-bottom:0}.heading{background:var(--panel);font-weight:600;color:var(--muted)}
.name{overflow:hidden;text-overflow:ellipsis;white-space:nowrap;background:none;text-align:left;cursor:pointer}
.name:focus-visible{outline:2px solid var(--accent)}.track{position:relative;background:#253247;height:17px;border-radius:4px}
.bar{position:absolute;top:2px;height:13px;background:#64b5ef;border-radius:3px;min-width:2px}
.bar.error{background:var(--error)}.error-label{color:var(--error)}.ok-label{color:#a4d9b5}
#detail{white-space:pre-wrap;overflow-wrap:anywhere;background:var(--panel);padding:14px;border-radius:8px}
#notice{color:#ffd28b}footer{font-size:12px;color:var(--muted);margin-top:24px}
@media(max-width:640px){main{padding:18px 12px}.metric{min-width:115px}.controls{align-items:stretch}}
</style>
</head>
<body><main>
<header><h1>TraceWeaver · Trace explorer</h1><p>Offline execution waterfall · local capture · observed spans only</p></header>
<section class="metrics" aria-label="Selected trace metrics">
<div class="metric">Traces<strong id="trace-count">0</strong></div>
<div class="metric">Spans<strong id="span-count">0</strong></div>
<div class="metric">Observed duration<strong id="duration">—</strong></div>
<div class="metric">Failed spans<strong id="errors">0</strong></div>
</section>
<section class="controls" aria-label="Filters">
<label>Trace<select id="trace-select"></select></label>
<label>Find operation<input type="search" id="search" placeholder="Name, kind or span ID"></label>
<label class="check"><input type="checkbox" id="errors-only">Errors only</label>
</section>
<p id="notice" role="status"></p><p id="visible" class="muted"></p>
<section class="table" aria-label="Span timeline">
<div class="row heading"><span>Operation</span><span>Relative timeline</span><span>Duration</span><span>Status</span></div>
<div id="rows"></div>
</section>
<h2>Span details</h2><pre id="detail">Select an operation to inspect its metadata.</pre>
<footer>Generated locally. No external assets, requests or raw prompt/response attributes. Span names and IDs may still be sensitive. Waterfall positions represent observed time, not causal or critical-path analysis.</footer>
</main>
<script id="trace-data" type="application/json">__TRACE_DATA__</script>
<script>
"use strict";
const traces = JSON.parse(document.getElementById("trace-data").textContent);
const byId = id => document.getElementById(id);
const selector = byId("trace-select");
const query = byId("search");
const errorOnly = byId("errors-only");
const duration = value => value.toFixed(2) + " ms";
function add(tag, text, className) {
  const node = document.createElement(tag);
  if (text !== null) node.textContent = text;
  if (className) node.className = className;
  return node;
}
traces.forEach((trace, index) => {
  const option = add("option", trace.id + " (" + trace.spans.length + " spans)");
  option.value = String(index);
  selector.append(option);
});
byId("trace-count").textContent = String(traces.length);
function render() {
  const trace = traces[Number(selector.value)];
  const container = byId("rows");
  container.replaceChildren();
  byId("detail").textContent = "Select an operation to inspect its metadata.";
  if (!trace) {
    byId("visible").textContent = "No traces in this capture.";
    return;
  }
  byId("span-count").textContent = String(trace.spans.length);
  byId("duration").textContent = duration(trace.duration_ms);
  byId("errors").textContent = String(trace.errors);
  byId("notice").textContent = trace.duplicates ? trace.duplicates + " duplicate span IDs; parent relationships may be ambiguous." : "";
  const term = query.value.toLowerCase();
  const selected = trace.spans.filter(span =>
    (!errorOnly.checked || span.failed) &&
    (span.name + " " + span.kind + " " + span.id).toLowerCase().includes(term)
  );
  byId("visible").textContent = "Showing " + selected.length + " of " + trace.spans.length + " spans";
  const fragment = document.createDocumentFragment();
  selected.forEach(span => {
    const row = add("div", null, "row span-row");
    const name = add("button", span.name, "name");
    name.style.paddingLeft = (8 + Math.min(span.depth, 8) * 12) + "px";
    name.title = span.kind + " · " + span.relation;
    name.addEventListener("click", () => {
      byId("detail").textContent = JSON.stringify(span, null, 2);
    });
    const track = add("div", null, "track");
    const bar = add("div", null, span.failed ? "bar error" : "bar");
    const scale = Math.max(trace.duration_ms, 0.000001);
    bar.style.left = Math.min(99.8, 100 * span.offset_ms / scale) + "%";
    bar.style.width = Math.min(100 - 100 * span.offset_ms / scale, 100 * span.duration_ms / scale) + "%";
    track.append(bar);
    row.append(name, track, add("span", duration(span.duration_ms)),
               add("span", span.failed ? "ERROR" : "OK", span.failed ? "error-label" : "ok-label"));
    fragment.append(row);
  });
  container.append(fragment);
}
selector.addEventListener("change", render);
query.addEventListener("input", render);
errorOnly.addEventListener("change", render);
render();
</script>
</body></html>
"""
