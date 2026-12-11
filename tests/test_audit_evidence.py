import json

from traceweaver.audit_evidence import verify_evidence
from traceweaver.compare import main
from traceweaver.evaluation import evaluate


def test_comparison_evidence(tmp_path, capsys):
    report = evaluate([{"id": "a", "grader": "exact", "expected": "ok"}],
                      [{"id": "a", "actual": "ok"}])
    a, b = tmp_path / "a.json", tmp_path / "b.json"
    for path in (a, b):
        path.write_text(json.dumps(report), encoding="utf-8")
    args = [str(a), str(b), "--review-evidence", "--baseline-cost-usd", "0.10",
            "--candidate-cost-usd", "0.31", "--max-cost-increase-usd", "0.20"]
    assert main(args) == 1
    result = json.loads(capsys.readouterr().out)
    assert result["review_evidence"]["baseline_report_sha256"] == (
        result["review_evidence"]["candidate_report_sha256"])
    assert "observed_costs_sha256" in result["review_evidence"]
    digest = result["evidence_sha256"]
    assert verify_evidence(result, digest)
    result["passed"] = True
    assert not verify_evidence(result, digest)


def test_malformed_evidence_fails_closed():
    assert not verify_evidence({"evidence_sha256": "x", "bad": float("nan")}, "x")
    cyclic = {"evidence_sha256": "x"}
    cyclic["cycle"] = cyclic
    assert not verify_evidence(cyclic, "x")
