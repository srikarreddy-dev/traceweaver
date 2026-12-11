import pytest

from traceweaver.evaluation import evaluate, main

CASES = [
    {"id": "a", "grader": "exact", "expected": "ok"},
    {"id": "b", "grader": "contains", "expected": "citation"},
    {"id": "c", "grader": "json_equal", "expected": {"a": 1, "b": True}},
]


def test_grading_and_missing():
    report = evaluate(CASES, [{"id": "a", "actual": "ok"},
                              {"id": "c", "actual": '{"b":true,"a":1}'}])
    assert report["summary"] == {"cases": 3, "passed": 2, "failed": 0,
                                  "missing": 1, "pass_rate": 2 / 3}
    assert report["cases"][1]["status"] == "missing"
    assert len(report["dataset_sha256"]) == 64
    assert report["dataset_sha256"] == evaluate(list(reversed(CASES)), [])["dataset_sha256"]


def test_json_distinguishes_boolean_and_number():
    assert evaluate(CASES, [{"id": "c", "actual": '{"a":1,"b":1}'}])["summary"]["passed"] == 0


def test_invalid_ids_and_grader():
    with pytest.raises(ValueError, match="duplicate"):
        evaluate(CASES + [CASES[0]], [])
    with pytest.raises(ValueError, match="unknown case"):
        evaluate(CASES, [{"id": "x", "actual": ""}])
    with pytest.raises(ValueError, match="unknown grader"):
        evaluate([{"id": "x", "grader": "llm", "expected": ""}], [])


def test_cli_gate(tmp_path):
    import json

    cases = tmp_path / "cases.json"
    outputs = tmp_path / "outputs.json"
    report = tmp_path / "report.json"
    cases.write_text(json.dumps(CASES), encoding="utf-8")
    outputs.write_text("[]", encoding="utf-8")
    assert main([str(cases), str(outputs), "--output", str(report), "--require-all"]) == 1
    assert json.loads(report.read_text(encoding="utf-8"))["summary"]["missing"] == 3


def test_duplicate_json_keys_are_rejected(tmp_path):
    from traceweaver.evaluation import read_document

    path = tmp_path / "duplicate.json"
    path.write_text('{"x":1,"x":2}', encoding="utf-8")
    with pytest.raises(ValueError, match="duplicate"):
        read_document(path)
    report = evaluate(CASES, [{"id": "c", "actual": '{"a":0,"a":1,"b":true}'}])
    assert report["summary"]["passed"] == 0
