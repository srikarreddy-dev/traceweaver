import pytest

from traceweaver.budgets import cost_budget


def test_exact_budget():
    assert cost_budget("0.10", "0.30", "0.20")["passed"]
    assert not cost_budget("0.10", "0.300000001", "0.20")["passed"]


@pytest.mark.parametrize("bad", [None, "NaN", "Infinity", "-1", "1e-100", "1e100"])
def test_missing_or_invalid_cost(bad):
    with pytest.raises(ValueError):
        cost_budget(bad, "0", "0")
