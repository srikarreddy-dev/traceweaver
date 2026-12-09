"""Offline token and cost attribution using user-supplied unit prices."""
from __future__ import annotations

import argparse
import json
from collections import defaultdict
from decimal import Decimal, InvalidOperation
from pathlib import Path

from .ingest import read_jsonl
from .models import Span

MILLION = Decimal(1000000)


def _price(value) -> Decimal:
    if not isinstance(value, str):
        raise TypeError("prices must be decimal strings")
    try:
        rate = Decimal(value)
    except InvalidOperation as error:
        raise ValueError("invalid price") from error
    if not rate.is_finite() or not 0 <= rate <= 1000000:
        raise ValueError("price out of range")
    if rate.as_tuple().exponent < -12:
        raise ValueError("price precision exceeds 12 decimal places")
    return rate


def load_prices(document: dict) -> tuple[str, dict]:
    currency = document["currency"]
    if not isinstance(currency, str) or len(currency) != 3 or not currency.isascii() or not currency.isalpha():
        raise ValueError("currency must be a three-letter code")
    models = document["models"]
    if not isinstance(models, dict):
        raise TypeError("models must be an object")
    prices = {}
    for model, entry in models.items():
        prices[model] = (_price(entry["input_per_million"]), _price(entry["output_per_million"]))
    return currency.upper(), prices


def _row():
    return {"usage_spans": 0, "input_tokens": 0, "output_tokens": 0,
            "priced_spans": 0, "unpriced_spans": 0, "incomplete_spans": 0,
            "invalid_spans": 0, "estimated_cost": Decimal(0)}


def _token(value):
    return value if type(value) is int and 0 <= value <= 2**63 - 1 else None


def _render(row):
    return {**row, "estimated_cost": format(row["estimated_cost"], "f")}


def attribute_cost(spans: list[Span], pricing: dict) -> dict:
    currency, prices = load_prices(pricing)
    by_model = defaultdict(_row)
    by_trace = defaultdict(_row)
    total = _row()
    seen = set()
    duplicate_spans = 0
    for span in spans:
        identity = (span.trace_id, span.span_id)
        if identity in seen:
            duplicate_spans += 1
            continue
        seen.add(identity)
        attrs = span.attributes
        keys = ("gen_ai.usage.input_tokens", "gen_ai.usage.output_tokens")
        if not any(key in attrs for key in keys):
            continue
        model = attrs.get("gen_ai.response.model") or attrs.get("gen_ai.request.model")
        if not isinstance(model, str) or not model:
            model = "(unknown model)"
        counts = [_token(attrs.get(key)) for key in keys]
        invalid = any(key in attrs and count is None for key, count in zip(keys, counts, strict=True))
        incomplete = any(count is None for count in counts)
        priced = not incomplete and model in prices
        cost = Decimal(0)
        if priced:
            cost = (Decimal(counts[0]) * prices[model][0]
                    + Decimal(counts[1]) * prices[model][1]) / MILLION
        for row in (total, by_model[model], by_trace[span.trace_id]):
            row["usage_spans"] += 1
            row["input_tokens"] += counts[0] or 0
            row["output_tokens"] += counts[1] or 0
            row["priced_spans"] += int(priced)
            row["unpriced_spans"] += int(not priced)
            row["incomplete_spans"] += int(incomplete)
            row["invalid_spans"] += int(invalid)
            row["estimated_cost"] += cost
    return {"currency": currency, "summary": _render(total),
            "by_model": {key: _render(row) for key, row in sorted(by_model.items())},
            "by_trace": {key: _render(row) for key, row in sorted(by_trace.items())},
            "duplicate_spans_ignored": duplicate_spans,
            "note": "Estimate for priced complete usage spans only; not an invoice."}


def main(argv=None):
    parser = argparse.ArgumentParser(prog="traceweaver-cost")
    parser.add_argument("input", type=Path)
    parser.add_argument("--pricing", required=True, type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args(argv)
    try:
        result = attribute_cost(list(read_jsonl(args.input)),
                                json.loads(args.pricing.read_text(encoding="utf-8")))
        text = json.dumps(result, indent=2, allow_nan=False)
        if args.output:
            args.output.write_text(text + "\n", encoding="utf-8")
        else:
            print(text)
    except (OSError, ValueError, TypeError, KeyError, InvalidOperation) as error:
        parser.exit(2, f"traceweaver-cost: {error}\n")
    return 0
