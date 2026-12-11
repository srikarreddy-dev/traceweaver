"""Fingerprints of comparison inputs and decisions, not signed attestations."""
import hashlib
import json


def fingerprint(value):
    raw = json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def attach_evidence(result, baseline, candidate, trace_digests=None, observed_costs=None):
    evidence = {"schema_version": 1,
                "baseline_report_sha256": fingerprint(baseline),
                "candidate_report_sha256": fingerprint(candidate)}
    if trace_digests is not None:
        evidence["trace_capture_sha256"] = trace_digests
    if observed_costs is not None:
        evidence["observed_costs_sha256"] = fingerprint(observed_costs)
    body = {**result, "review_evidence": evidence}
    return {**body, "evidence_sha256": fingerprint(body)}


def verify_evidence(report, expected_sha256):
    if not isinstance(report, dict) or "evidence_sha256" not in report:
        return False
    body = {key: value for key, value in report.items() if key != "evidence_sha256"}
    try:
        return report["evidence_sha256"] == expected_sha256 == fingerprint(body)
    except (TypeError, ValueError, RecursionError, UnicodeError):
        return False
