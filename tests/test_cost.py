from decimal import Decimal

import pytest

from traceweaver.cost import attribute_cost, load_prices
from traceweaver.models import Span

PRICES = {"currency": "USD", "models": {
    "demo": {"input_per_million": "2.50", "output_per_million": "10"},
}}


def span(id_, model="demo", input_=1000, output=500):
    return Span("t", id_, "generation", 1, 2, attributes={
        "gen_ai.request.model": model, "gen_ai.usage.input_tokens": input_,
        "gen_ai.usage.output_tokens": output,
    })


def test_cost_and_missing_data():
    one = span("s")
    result = attribute_cost([one, one, span("unknown", "other"),
                             span("invalid", input_=True), span("partial", output=None)], PRICES)
    summary = result["summary"]
    assert Decimal(summary["estimated_cost"]) == Decimal("0.0075")
    assert summary["usage_spans"] == 4
    assert summary["priced_spans"] == 1
    assert summary["unpriced_spans"] == 3
    assert summary["invalid_spans"] == 2
    assert result["duplicate_spans_ignored"] == 1
    assert result["by_trace"]["t"] == summary


@pytest.mark.parametrize("bad", ["NaN", "-1", "Infinity", 1.2])
def test_bad_prices(bad):
    with pytest.raises((TypeError, ValueError)):
        load_prices({"currency": "USD", "models": {
            "demo": {"input_per_million": bad, "output_per_million": "1"},
        }})
