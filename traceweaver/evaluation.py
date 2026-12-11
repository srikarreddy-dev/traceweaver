"""Deterministic offline task evaluation; never invokes a model."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

MAX_DOCUMENT_BYTES = 10 * 1024 * 1024
MAX_CASES = 10000
MAX_TEXT = 65536
GRADERS = {"exact", "contains", "json_equal"}


def read_document(path: Path):
    with path.open("rb") as handle:
        raw = handle.read(MAX_DOCUMENT_BYTES + 1)
    if len(raw) > MAX_DOCUMENT_BYTES:
        raise ValueError("JSON document exceeds 10 MiB")
    return json.loads(raw, parse_constant=_reject_constant, object_pairs_hook=_unique)


def _unique(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate JSON object key")
        result[key] = value
    return result


def _reject_constant(value):
    raise ValueError(f"non-finite JSON constant: {value}")


def canonical(value) -> str:
    return json.dumps(value, sort_keys=True, ensure_ascii=True, separators=(",", ":"),
                      allow_nan=False)


def _index(rows, key):
    if not isinstance(rows, list):
        raise TypeError("expected JSON array")
    if len(rows) > MAX_CASES:
        raise ValueError("too many records")
    indexed = {}
    for row in rows:
        if not isinstance(row, dict):
            raise TypeError("record must be an object")
        identity = row.get(key)
        if not isinstance(identity, str) or not identity or len(identity) > 128:
            raise ValueError("invalid case ID")
        if identity in indexed:
            raise ValueError(f"duplicate case ID: {identity}")
        indexed[identity] = row
    return indexed


def _validate_case(case):
    grader = case.get("grader")
    if grader not in GRADERS:
        raise ValueError("unknown grader")
    expected = case["expected"]
    if grader != "json_equal":
        if not isinstance(expected, str):
            raise TypeError("text grader expects a string")
        if len(expected) > MAX_TEXT or (grader == "contains" and not expected):
            raise ValueError("invalid expected text")
    if len(canonical(expected)) > MAX_TEXT:
        raise ValueError("expected value too large")


def _grade(case, actual: str) -> bool:
    expected = case["expected"]
    if case["grader"] == "exact":
        return actual == expected
    if case["grader"] == "contains":
        return expected in actual
    try:
        return canonical(json.loads(actual, parse_constant=_reject_constant, object_pairs_hook=_unique)) == canonical(expected)
    except (ValueError, TypeError, RecursionError):
        return False


def evaluate(cases, outputs, label: str = "run") -> dict:
    if not isinstance(label, str) or not label.strip() or len(label) > 128:
        raise ValueError("invalid run label")
    expected = _index(cases, "id")
    observed = _index(outputs, "id")
    if not expected:
        raise ValueError("dataset must contain at least one case")
    if set(observed) - set(expected):
        raise ValueError("outputs contain unknown case IDs")
    for case in expected.values():
        _validate_case(case)
    rows = []
    for identity, case in sorted(expected.items()):
        if identity not in observed:
            status = "missing"
        else:
            actual = observed[identity]["actual"]
            if not isinstance(actual, str):
                raise TypeError("actual output must be text")
            if len(actual) > MAX_TEXT:
                raise ValueError("actual output too large")
            status = "pass" if _grade(case, actual) else "fail"
        rows.append({"id": identity, "grader": case["grader"], "status": status,
                     "score": int(status == "pass")})
    # Hash the grading contract, not unrelated descriptive metadata.
    contract = [{"id": identity, "grader": case["grader"], "expected": case["expected"]}
                for identity, case in sorted(expected.items())]
    digest = hashlib.sha256(canonical(contract).encode()).hexdigest()
    passed = sum(row["score"] for row in rows)
    return {"schema_version": 1, "label": label, "dataset_sha256": digest,
            "summary": {"cases": len(rows), "passed": passed,
                        "failed": sum(row["status"] == "fail" for row in rows),
                        "missing": sum(row["status"] == "missing" for row in rows),
                        "pass_rate": passed / len(rows)},
            "cases": rows}


def main(argv=None):
    parser = argparse.ArgumentParser(prog="traceweaver-eval")
    parser.add_argument("dataset", type=Path)
    parser.add_argument("outputs", type=Path)
    parser.add_argument("--label", default="run")
    parser.add_argument("--output", type=Path)
    parser.add_argument("--require-all", action="store_true")
    args = parser.parse_args(argv)
    try:
        report = evaluate(read_document(args.dataset), read_document(args.outputs), args.label)
        content = json.dumps(report, indent=2, allow_nan=False) + "\n"
        if args.output:
            args.output.write_text(content, encoding="utf-8")
        else:
            print(content, end="")
    except (OSError, ValueError, TypeError, KeyError, RecursionError) as error:
        parser.exit(2, f"traceweaver-eval: {error}\n")
    return int(args.require_all and report["summary"]["pass_rate"] != 1)
