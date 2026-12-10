"""Reviewed local comparison settings; no credentials or provider prices."""
import hashlib
import json
import math
import re
from pathlib import Path

from .budgets import cost_budget


def _unique(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate profile key")
        result[key] = value
    return result


def load_profile(path, expected_sha256=None):
    with Path(path).open("rb") as stream:
        raw = stream.read(65537)
    if len(raw) > 65536:
        raise ValueError("profile exceeds size limit")
    digest = hashlib.sha256(raw).hexdigest()
    if expected_sha256 is not None and expected_sha256 != digest:
        raise ValueError("profile fingerprint mismatch")
    data = json.loads(raw, object_pairs_hook=_unique)
    if not isinstance(data, dict) or set(data) != {
        "schema_version", "profile_id", "revision", "gates"
    }:
        raise ValueError("invalid profile fields")
    if type(data["schema_version"]) is not int or data["schema_version"] != 1:
        raise ValueError("unsupported schema")
    name, revision = data["profile_id"], data["revision"]
    if not isinstance(name, str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", name):
        raise ValueError("invalid profile ID")
    if type(revision) is not int or not 1 <= revision <= 2147483647:
        raise ValueError("invalid revision")
    gates = data["gates"]
    if not isinstance(gates, dict) or set(gates) != {
        "max_regressions", "max_pass_rate_drop", "max_p95_increase_ms", "max_cost_increase_usd"
    }:
        raise ValueError("all gate settings must be explicit")
    count = gates["max_regressions"]
    if type(count) is not int or not 0 <= count <= 1000000:
        raise ValueError("invalid regression limit")
    drop = gates["max_pass_rate_drop"]
    if type(drop) not in (float, int) or not 0 <= drop <= 1:
        raise ValueError("invalid pass-rate limit")
    p95 = gates["max_p95_increase_ms"]
    if p95 is not None and (type(p95) not in (float, int)
                            or not 0 <= p95 <= 1e12 or not math.isfinite(p95)):
        raise ValueError("invalid latency limit")
    cost = gates["max_cost_increase_usd"]
    if cost is not None:
        cost_budget("0", "0", cost)
    return gates, {"profile_id": name, "revision": revision, "sha256": digest}
