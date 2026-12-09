"""Build the static portfolio demo from real TraceWeaver outputs and synthetic inputs."""
from __future__ import annotations

import argparse
import base64
import json
import os
import shutil
from datetime import UTC, datetime
from pathlib import Path

from traceweaver import __version__
from traceweaver.analyze import analyze_spans
from traceweaver.benchmark import run_benchmark
from traceweaver.compare import compare
from traceweaver.evaluation import evaluate, read_document
from traceweaver.ingest import read_jsonl
from traceweaver.timeline import render_timeline

ROOT = Path(__file__).resolve().parents[1]


def write_json(path, value):
    path.write_text(json.dumps(value, indent=2, allow_nan=False) + "\n", encoding="utf-8")


def build(output, count=50_000):
    output.mkdir(parents=True, exist_ok=True)
    examples = ROOT / "examples"
    spans = list(read_jsonl(examples / "agent-traces.jsonl"))
    report = analyze_spans(spans)
    dataset = read_document(examples / "eval-dataset.json")
    baseline = evaluate(dataset, read_document(examples / "eval-baseline.json"), "baseline")
    candidate = evaluate(dataset, read_document(examples / "eval-candidate.json"), "candidate")
    comparison = compare(baseline, candidate)
    benchmark = run_benchmark(spans=count, traces=min(count, 1000),
                              batch_size=1000, repetitions=10)
    if not benchmark["verification"]["ok"] or benchmark["exported_spans"] != count:
        raise RuntimeError("benchmark correctness checks failed")
    benchmark["provenance"] = {
        "generated_utc": datetime.now(UTC).isoformat(),
        "commit": os.environ.get("GITHUB_SHA", "local"),
        "workflow_run": os.environ.get("GITHUB_RUN_ID", "local"),
        "logical_cpus": os.cpu_count(),
        "runner_os": os.environ.get("RUNNER_OS", "local"),
    }
    cpuinfo = Path("/proc/cpuinfo")
    if cpuinfo.is_file():
        for line in cpuinfo.read_text(encoding="utf-8").splitlines():
            if line.startswith("model name"):
                benchmark["provenance"]["cpu_model"] = line.split(":", 1)[1].strip()
                break
    write_json(output / "benchmark.json", benchmark)
    write_json(output / "report.json", report)
    write_json(output / "comparison.json", comparison)
    payload = {"version": __version__, "summary": report["summary"],
               "comparison": comparison, "benchmark": benchmark}
    (output / "data.js").write_text(
        "window.TRACEWEAVER_DEMO = " + json.dumps(payload, allow_nan=False) + ";\n",
        encoding="utf-8",
    )
    (output / "timeline.html").write_text(render_timeline(spans), encoding="utf-8")
    for name in ("index.html", "app.js"):
        shutil.copyfile(ROOT / "demo" / name, output / name)
    return output


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--spans", type=int, default=50_000)
    parser.add_argument("--emit-files", action="store_true",
                        help="Print base64 of the synthetic static build for reproducible deployment")
    args = parser.parse_args()
    directory = build(args.output, args.spans)
    if args.emit_files:
        for name in ("index.html", "app.js", "data.js", "timeline.html",
                     "benchmark.json", "report.json", "comparison.json"):
            encoded = base64.b64encode((directory / name).read_bytes()).decode("ascii")
            print(f"DEMO_FILE {name} {encoded}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
