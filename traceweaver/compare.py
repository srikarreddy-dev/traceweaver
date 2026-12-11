"""Compare two offline evaluation runs with explicit regression gates."""
from __future__ import annotations

import argparse
import json
import math
import re
from pathlib import Path

from .analyze import analyze_spans
from .audit_evidence import attach_evidence, fingerprint
from .budgets import cost_budget
from .evaluation import GRADERS, _index, read_document
from .ingest import read_jsonl
from .regression_profile import load_profile


def _validated(report):
    if not isinstance(report, dict) or type(report.get("schema_version")) is not int or report["schema_version"] != 1:
        raise ValueError("unsupported evaluation report schema")
    digest = report.get("dataset_sha256")
    if not isinstance(digest, str) or not re.fullmatch(r"[0-9a-f]{64}", digest):
        raise ValueError("invalid dataset fingerprint")
    label = report.get("label")
    if not isinstance(label, str) or not label.strip() or len(label) > 128:
        raise ValueError("invalid report label")
    rows = _index(report["cases"], "id")
    if not rows:
        raise ValueError("evaluation report has no cases")
    for row in rows.values():
        if row["status"] not in {"pass", "fail", "missing"} or row["grader"] not in GRADERS:
            raise ValueError("invalid evaluation row")
        if type(row["score"]) is not int or row["score"] != int(row["status"] == "pass"):
            raise ValueError("inconsistent case score")
    counts = {status: sum(row["status"] == status for row in rows.values())
              for status in ("pass", "fail", "missing")}
    summary = report.get("summary")
    expected = {"cases": len(rows), "passed": counts["pass"], "failed": counts["fail"],
                "missing": counts["missing"], "pass_rate": counts["pass"] / len(rows)}
    if not isinstance(summary, dict) or summary != expected:
        raise ValueError("inconsistent evaluation summary")
    if any(type(summary[key]) is not int for key in ("cases", "passed", "failed", "missing")):
        raise ValueError("invalid summary counts")
    if type(summary["pass_rate"]) not in (int, float):
        raise ValueError("invalid pass rate")
    return rows


def compare(baseline, candidate, max_regressions=0, max_drop=0.0):
    if max_regressions < 0 or not math.isfinite(max_drop) or not 0 <= max_drop <= 1:
        raise ValueError("invalid regression thresholds")
    left, right = _validated(baseline), _validated(candidate)
    if baseline["dataset_sha256"] != candidate["dataset_sha256"] or set(left) != set(right):
        raise ValueError("reports must use the same grading contract and case IDs")
    regressions, improvements, changes = [], [], []
    for key in sorted(left):
        before, after = left[key], right[key]
        if before["grader"] != after["grader"]:
            raise ValueError("grader changed for an existing case")
        if before["status"] != after["status"]:
            changes.append({"id": key, "before": before["status"], "after": after["status"]})
        if before["status"] == "pass" and after["status"] != "pass":
            regressions.append(key)
        if before["status"] != "pass" and after["status"] == "pass":
            improvements.append(key)
    left_rate = sum(row["status"] == "pass" for row in left.values()) / len(left)
    right_rate = sum(row["status"] == "pass" for row in right.values()) / len(right)
    delta = right_rate - left_rate
    return {"schema_version": 1, "dataset_sha256": baseline["dataset_sha256"],
            "baseline": {"label": baseline["label"], "pass_rate": left_rate},
            "candidate": {"label": candidate["label"], "pass_rate": right_rate},
            "pass_rate_delta": delta, "regressions": regressions, "improvements": improvements,
            "changes": changes,
            "gates": {"max_regressions": max_regressions, "max_pass_rate_drop": max_drop},
            "passed": len(regressions) <= max_regressions and delta >= -max_drop - 1e-12}


def compare_traces(baseline, candidate):
    left = analyze_spans(baseline)["summary"]
    right = analyze_spans(candidate)["summary"]
    if not left["trace_count"] or not right["trace_count"]:
        raise ValueError("both trace captures must contain spans")
    keys = ("trace_count", "span_count", "error_rate", "tool_failure_rate",
            "trace_latency_p50_ms", "trace_latency_p95_ms")
    return {"baseline": {key: left[key] for key in keys},
            "candidate": {key: right[key] for key in keys},
            "delta": {key: round(right[key] - left[key], 6) for key in keys},
            "note": "Independent observed trace samples; compare equivalent workloads."}


def main(argv=None):
    parser = argparse.ArgumentParser(prog="traceweaver-compare")
    parser.add_argument("baseline", type=Path)
    parser.add_argument("candidate", type=Path)
    parser.add_argument("--max-regressions", type=int)
    parser.add_argument("--max-pass-rate-drop", type=float,
                        help="Maximum allowed absolute fractional drop, e.g. 0.05")
    parser.add_argument("--baseline-traces", type=Path)
    parser.add_argument("--candidate-traces", type=Path)
    parser.add_argument("--max-p95-increase-ms", type=float)
    parser.add_argument("--baseline-cost-usd")
    parser.add_argument("--candidate-cost-usd")
    parser.add_argument("--max-cost-increase-usd")
    parser.add_argument("--profile", type=Path)
    parser.add_argument("--expected-profile-sha256")
    parser.add_argument("--review-evidence", action="store_true")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args(argv)
    evidence = None
    threshold_names = ("max_regressions", "max_pass_rate_drop",
                       "max_p95_increase_ms", "max_cost_increase_usd")
    if args.expected_profile_sha256 is not None and args.profile is None:
        parser.error("fingerprint requires --profile")
    if args.profile:
        if any(getattr(args, name) is not None for name in threshold_names):
            parser.error("profile thresholds cannot be overridden")
        try:
            gates, evidence = load_profile(args.profile, args.expected_profile_sha256)
        except (OSError, ValueError, TypeError, RecursionError) as error:
            parser.exit(2, f"traceweaver-compare: {error}\n")
        for name in threshold_names:
            setattr(args, name, gates[name])
    else:
        if args.max_regressions is None:
            args.max_regressions = 0
        if args.max_pass_rate_drop is None:
            args.max_pass_rate_drop = 0.0
    if bool(args.baseline_traces) != bool(args.candidate_traces):
        parser.error("provide both trace captures")
    if args.max_p95_increase_ms is not None and (
        not args.baseline_traces or not math.isfinite(args.max_p95_increase_ms)
        or args.max_p95_increase_ms < 0
    ):
        parser.error("p95 gate requires both trace captures and a finite nonnegative limit")
    costs = (args.baseline_cost_usd, args.candidate_cost_usd, args.max_cost_increase_usd)
    if any(value is not None for value in costs) and any(value is None for value in costs):
        parser.error("provide all three cost options together")
    try:
        baseline = read_document(args.baseline)
        candidate = read_document(args.candidate)
        trace_digests = None
        result = compare(baseline, candidate, args.max_regressions, args.max_pass_rate_drop)
        if args.baseline_traces:
            baseline_spans = list(read_jsonl(args.baseline_traces))
            candidate_spans = list(read_jsonl(args.candidate_traces))
            result["trace_comparison"] = compare_traces(baseline_spans, candidate_spans)
            if args.review_evidence:
                trace_digests = {
                    "baseline": fingerprint([span.to_dict() for span in baseline_spans]),
                    "candidate": fingerprint([span.to_dict() for span in candidate_spans]),
                }
            if args.max_p95_increase_ms is not None:
                delta = result["trace_comparison"]["delta"]["trace_latency_p95_ms"]
                result["gates"]["max_p95_increase_ms"] = args.max_p95_increase_ms
                result["passed"] = result["passed"] and delta <= args.max_p95_increase_ms
        if costs[0] is not None:
            result["cost_comparison"] = cost_budget(*costs)
            result["gates"]["max_cost_increase_usd"] = costs[2]
            result["passed"] = result["passed"] and result["cost_comparison"]["passed"]
        if evidence is not None:
            result["regression_profile"] = evidence
        if args.review_evidence:
            result = attach_evidence(result, baseline, candidate, trace_digests,
                                     costs if costs[0] is not None else None)
        content = json.dumps(result, indent=2, allow_nan=False) + "\n"
        if args.output:
            args.output.write_text(content, encoding="utf-8")
        else:
            print(content, end="")
    except (OSError, ValueError, TypeError, KeyError, RecursionError) as error:
        parser.exit(2, f"traceweaver-compare: {error}\n")
    return int(not result["passed"])
