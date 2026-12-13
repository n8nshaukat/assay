"""Scorer library. Each scorer returns (score 0..1 or None for skipped, detail str)."""
from __future__ import annotations

import json
import re
from typing import Any, Callable

import jsonschema


def _pick(value: Any, path: str | None) -> Any:
    """Extract a dot-path field (e.g. 'result.total') from nested dicts/lists."""
    if not path:
        return value
    for part in path.split("."):
        if isinstance(value, dict):
            value = value.get(part)
        elif isinstance(value, list) and part.isdigit():
            value = value[int(part)]
        else:
            return None
    return value


def exact(output, expected, cfg):
    if cfg.get("unordered") and isinstance(output, list) and isinstance(expected, list):
        ok = sorted(map(json.dumps, output)) == sorted(map(json.dumps, expected))
    else:
        ok = output == expected
    return (1.0 if ok else 0.0), ("" if ok else f"expected {expected!r}, got {output!r}")


def _within(o, e, cfg) -> bool:
    try:
        o, e = float(o), float(e)
    except (TypeError, ValueError):
        return False
    if "pct" in cfg:
        return abs(o - e) <= abs(e) * cfg["pct"] / 100.0
    return abs(o - e) <= cfg.get("abs", 0.0)


def numeric_tol(output, expected, cfg):
    if isinstance(expected, dict):
        keys = list(expected)
        bad = [k for k in keys if not _within((output or {}).get(k), expected[k], cfg)]
        score = (len(keys) - len(bad)) / len(keys) if keys else 1.0
        return score, ("" if not bad else "out of tolerance: " + ", ".join(
            f"{k}: expected {expected[k]}, got {(output or {}).get(k)}" for k in bad))
    ok = _within(output, expected, cfg)
    return (1.0 if ok else 0.0), ("" if ok else f"expected {expected} (tol {cfg}), got {output}")


def set_f1(output, expected, cfg):
    o = set(map(str, output or []))
    e = set(map(str, expected or []))
    if not o and not e:
        return 1.0, ""
    tp = len(o & e)
    p = tp / len(o) if o else 0.0
    r = tp / len(e) if e else 0.0
    f1 = 2 * p * r / (p + r) if (p + r) else 0.0
    metric = cfg.get("metric", "f1")
    score = {"f1": f1, "precision": p, "recall": r}[metric]
    detail = "" if score == 1.0 else f"missing {sorted(e - o)}, extra {sorted(o - e)}"
    return score, detail


def field_accuracy(output, expected, cfg):
    weights = cfg.get("weights", {})
    tol = cfg.get("tolerance", {})
    total = got = 0.0
    misses = []
    for k, ev in expected.items():
        w = weights.get(k, 1)
        total += w
        ov = (output or {}).get(k)
        ok = _within(ov, ev, tol[k]) if k in tol else ov == ev
        if ok:
            got += w
        else:
            misses.append(f"{k}: expected {ev!r}, got {ov!r}")
    return (got / total if total else 1.0), "; ".join(misses)


def regex(output, expected, cfg):
    ok = re.search(expected, str(output), re.S) is not None
    return (1.0 if ok else 0.0), ("" if ok else f"no match for /{expected}/")


def contains(output, expected, cfg):
    needles = expected if isinstance(expected, list) else [expected]
    text = output if isinstance(output, str) else json.dumps(output)
    missing = [n for n in needles if n not in text]
    return (len(needles) - len(missing)) / len(needles), (f"missing {missing}" if missing else "")


def schema_valid(output, expected, cfg):
    try:
        jsonschema.validate(output, expected)
        return 1.0, ""
    except jsonschema.ValidationError as e:
        return 0.0, f"schema: {e.message}"


def trace_check(output, expected, cfg):
    trace = (output or {}).get("trace", []) if isinstance(output, dict) else []
    required = expected.get("required", [])
    forbidden = expected.get("forbidden", [])
    problems = [f"missing step {s}" for s in required if s not in trace]
    problems += [f"forbidden step {s}" for s in forbidden if s in trace]
    if expected.get("ordered") and not problems:
        idx = [trace.index(s) for s in required]
        if idx != sorted(idx):
            problems.append(f"steps out of order: {trace}")
    checks = len(required) + len(forbidden) + (1 if expected.get("ordered") else 0)
    score = 1.0 if not problems else max(0.0, 1 - len(problems) / max(checks, 1))
    return score, "; ".join(problems)


def budget(kind: str) -> Callable:
    def _s(output, expected, cfg):
        val = cfg.get("_measured", {}).get(kind)
        ok = val is not None and val <= expected
        return (1.0 if ok else 0.0), ("" if ok else f"{kind} {val} > budget {expected}")
    return _s


def rubric_judge(output, expected, cfg):
    from .judge import judge_scorer
    return judge_scorer(output, expected, cfg)


SCORERS: dict[str, Callable] = {
    "exact": exact,
    "numeric_tol": numeric_tol,
    "set_f1": set_f1,
    "field_accuracy": field_accuracy,
    "regex": regex,
    "contains": contains,
    "schema_valid": schema_valid,
    "trace_check": trace_check,
    "latency_ms": budget("latency_ms"),
    "cost_usd": budget("cost_usd"),
    "rubric_judge": rubric_judge,
}


def score(output, expected, scorer_cfg: dict, measured: dict, ctx: dict | None = None):
    kind = scorer_cfg["type"]
    if kind not in SCORERS:
        return None, f"unknown scorer {kind}"
    cfg = dict(scorer_cfg)
    cfg["_measured"] = measured
    cfg.update(ctx or {})
    output = _pick(output, cfg.get("field"))
    return SCORERS[kind](output, expected, cfg)
