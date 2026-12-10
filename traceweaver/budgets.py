"""Compare exact decimal cost totals for equivalent evaluation workloads."""

from decimal import Decimal, InvalidOperation


def cost_budget(baseline: str, candidate: str, max_increase: str) -> dict:
    """Amounts are explicit USD decimal strings, never estimated from missing usage."""
    def amount(value):
        if not isinstance(value, str) or len(value) > 40:
            raise ValueError("expected a bounded decimal string")
        try:
            result = Decimal(value)
        except InvalidOperation as error:
            raise ValueError("invalid cost") from error
        if not result.is_finite() or result < 0 or result > 10**12:
            raise ValueError("invalid cost")
        if result.as_tuple().exponent < -9:
            raise ValueError("at most nine decimal places")
        return result

    before, after, limit = map(amount, (baseline, candidate, max_increase))
    delta = after - before
    return {"schema_version": 1, "currency": "USD", "delta": format(delta, "f"),
            "passed": delta <= limit}
