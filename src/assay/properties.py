"""Property cases: rules that must hold for every generated input, not just hand-picked ones.

A property case generates many inputs (Hypothesis), calls the target with each, and checks
each named property. A failure is shrunk to the smallest input that still breaks the rule
and written as a fault report (results/faults/<case>--<property>.md). Reports, not fixes.

Case shape:
    input:
      generate:                       # strategy spec, see build() below
        item: {sampled_from: [a, b]}
        qty:  {integers: [0, 500]}
    expected: [total_never_negative, total_is_unit_times_qty]   # property names
    scorer: {type: property, module: my_props, examples: 300, seed: 1}

Property functions live in `module` (resolved from the suite dir):
    def total_never_negative(inp, out):          -> True/None = holds; False or "why" = broken
    def more_qty_never_cheaper(inp, out, call):  -> `call(other_input)` runs the target again
Raising AssertionError("why") also counts as broken. `no_crash` is always checked.

Score = properties that held / properties checked. Needs `pip install assay-evals[property]`.
"""
from __future__ import annotations

import datetime as dt
import importlib
import inspect
import json
import sys
from pathlib import Path

KEYWORDS = {"integers", "floats", "sampled_from", "booleans", "just", "text", "dates", "lists",
            "one_of", "optional", "dict", "python"}


def build(spec, suite_dir: Path):
    """Turn a YAML strategy spec into a Hypothesis strategy."""
    from hypothesis import strategies as st
    if isinstance(spec, dict) and len(spec) == 1 and next(iter(spec)) in KEYWORDS:
        (k, v), = spec.items()
        if k == "integers":
            lo, hi = (v + [None, None])[:2] if isinstance(v, list) else (None, None)
            return st.integers(min_value=lo, max_value=hi)
        if k == "floats":
            lo, hi = (v + [None, None])[:2] if isinstance(v, list) else (None, None)
            return st.floats(min_value=lo, max_value=hi, allow_nan=False, allow_infinity=False)
        if k == "sampled_from":
            return st.sampled_from(v)
        if k == "booleans":
            return st.booleans()
        if k == "just":
            return st.just(v)
        if k == "text":
            v = v if isinstance(v, dict) else {}
            return st.text(alphabet=v.get("alphabet"), min_size=v.get("min", 0), max_size=v.get("max", 20)) \
                if v.get("alphabet") else st.text(min_size=v.get("min", 0), max_size=v.get("max", 20))
        if k == "dates":
            lo, hi = (dt.date.fromisoformat(str(x)) for x in v)
            return st.dates(min_value=lo, max_value=hi).map(lambda d: d.isoformat())
        if k == "lists":
            return st.lists(build(v["of"], suite_dir), min_size=v.get("min", 0), max_size=v.get("max", 5),
                            unique_by=(lambda x: json.dumps(x, sort_keys=True)) if v.get("unique") else None)
        if k == "one_of":
            return st.one_of(*[build(s, suite_dir) for s in v])
        if k == "optional":
            return st.none() | build(v, suite_dir)
        if k == "dict":
            return st.fixed_dictionaries({f: build(s, suite_dir) for f, s in v.items()})
        if k == "python":
            return _load(v, suite_dir)()
    if isinstance(spec, dict):
        return st.fixed_dictionaries({f: build(s, suite_dir) for f, s in spec.items()})
    if isinstance(spec, list):
        return st.tuples(*[build(s, suite_dir) for s in spec]).map(list)
    return st.just(spec)


def _load(ref: str, suite_dir: Path):
    mod, _, fn = ref.partition(":")
    if str(suite_dir) not in sys.path:
        sys.path.insert(0, str(suite_dir))
    return getattr(importlib.import_module(mod), fn)


def _verdict(result):
    if result is None or result is True:
        return None
    if result is False:
        return "returned False"
    if isinstance(result, str):
        return result
    if isinstance(result, tuple) and result and not result[0]:
        return str(result[1]) if len(result) > 1 else "returned False"
    return None


def run_property_case(case: dict, suite_dir: Path, call) -> tuple[float | None, str, list[dict]]:
    """Returns (score, detail, faults). `call(input)` runs the system under test."""
    try:
        from hypothesis import HealthCheck, given, seed, settings
        from hypothesis import errors as herr
        from hypothesis import strategies as st  # noqa: F401
    except ImportError:
        return None, "hypothesis not installed (pip install 'assay-evals[property]')", []

    cfg = case["scorer"]
    names = case["expected"] if isinstance(case["expected"], list) else [case["expected"]]
    names = ["no_crash"] + [n for n in names if n != "no_crash"]
    strategy = build(case["input"]["generate"], suite_dir)
    examples, rng_seed = int(cfg.get("examples", 200)), int(cfg.get("seed", 0))

    faults, held = [], 0
    for name in names:
        if name == "no_crash":
            prop = None
        else:
            try:
                prop = _load(f"{cfg['module']}:{name}", suite_dir)
            except (ImportError, AttributeError, KeyError) as e:
                faults.append({"property": name, "input": None, "why": f"property not found: {e}"})
                continue
        wants_call = prop is not None and len(inspect.signature(prop).parameters) >= 3
        state = {"fail": None, "runs": 0}

        class _Broken(AssertionError):
            pass

        @seed(rng_seed)
        @settings(max_examples=examples, deadline=None, database=None, report_multiple_bugs=False,
                  suppress_health_check=list(HealthCheck), print_blob=False)
        @given(strategy)
        def check(inp):
            from hypothesis import assume
            state["runs"] += 1
            try:
                out = call(json.loads(json.dumps(inp)))
            except Exception as e:  # noqa: BLE001
                if prop is None:
                    state["fail"] = (inp, f"target raised {type(e).__name__}: {e}")
                    raise _Broken()
                assume(False)  # crashes are no_crash's job; keep this property's search on valid runs
                return
            if prop is None:
                return
            try:
                why = _verdict(prop(inp, out, call) if wants_call else prop(inp, out))
            except AssertionError as e:
                why = str(e) or "assertion failed"
            if why:
                state["fail"] = (inp, f"{why}; output {json.dumps(out, default=str)[:300]}")
                raise _Broken()

        try:
            check()
            held += 1
        except _Broken:
            inp, why = state["fail"]
            faults.append({"property": name, "input": inp, "why": why})
        except herr.Unsatisfiable:
            faults.append({"property": name, "input": None, "why": "not tested: every generated input crashed"})
        except Exception as e:  # noqa: BLE001  (property code itself errored)
            faults.append({"property": name, "input": state["fail"][0] if state["fail"] else None,
                           "why": f"property raised {type(e).__name__}: {e}"})

    score = held / len(names)
    detail = "; ".join(f"{f['property']} broken by {json.dumps(f['input'], default=str)}: {f['why']}"
                       for f in faults)
    return score, (detail or f"{len(names)} properties held over {examples} generated inputs each"), faults


def fault_report(case: dict, fault: dict, run_id: str, sha: str | None) -> str:
    return "\n".join([
        f"# Fault: {case['id']} / {fault['property']}",
        "",
        f"Run `{run_id}` · commit `{sha or 'n/a'}` · seed {case['scorer'].get('seed', 0)}",
        "",
        "## Smallest input that breaks it",
        "",
        "```json",
        json.dumps(fault["input"], indent=2, default=str),
        "```",
        "",
        "## What went wrong",
        "",
        fault["why"],
        "",
        "## To decide (a person, not the agent)",
        "",
        "- [ ] Real bug → fix the code, then add this input as an ordinary L1 regression case",
        "- [ ] Rule is wrong or too strict → change the property and note why",
        "- [ ] Input is impossible in practice → narrow the generator and note why",
        "",
    ])
