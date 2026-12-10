import hashlib
import json

import pytest

from traceweaver.compare import main
from traceweaver.evaluation import evaluate
from traceweaver.regression_profile import load_profile


def profile():
    return {"schema_version": 1, "profile_id": "review", "revision": 3,
            "gates": {"max_regressions": 0, "max_pass_rate_drop": 0,
                      "max_p95_increase_ms": None, "max_cost_increase_usd": "0.20"}}


def test_profile_gate_and_pin(tmp_path, capsys):
    path = tmp_path / "profile.json"
    raw = json.dumps(profile()).encode()
    path.write_bytes(raw)
    digest = hashlib.sha256(raw).hexdigest()
    report = evaluate([{"id": "a", "grader": "exact", "expected": "ok"}],
                      [{"id": "a", "actual": "ok"}])
    a, b = tmp_path / "a.json", tmp_path / "b.json"
    for file in (a, b):
        file.write_text(json.dumps(report), encoding="utf-8")
    args = [str(a), str(b), "--profile", str(path),
            "--expected-profile-sha256", digest, "--baseline-cost-usd", "0.10",
            "--candidate-cost-usd", "0.31"]
    assert main(args) == 1
    result = json.loads(capsys.readouterr().out)
    assert result["regression_profile"]["sha256"] == digest
    assert result["cost_comparison"]["passed"] is False
    with pytest.raises(SystemExit) as exc:
        main(args + ["--max-regressions", "10"])
    assert exc.value.code == 2
    path.write_bytes(raw + b" ")
    with pytest.raises(SystemExit) as exc:
        main(args)
    assert exc.value.code == 2


@pytest.mark.parametrize("field,value", [("max_regressions", True),
    ("max_pass_rate_drop", 1.1), ("max_p95_increase_ms", -1),
    ("max_cost_increase_usd", "NaN")])
def test_bad_gate(tmp_path, field, value):
    data = profile()
    data["gates"][field] = value
    path = tmp_path / "profile.json"
    path.write_text(json.dumps(data), encoding="utf-8")
    with pytest.raises(ValueError):
        load_profile(path)
