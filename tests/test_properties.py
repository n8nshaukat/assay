"""Property cases: generation, shrinking to the smallest failing input, crash detection, fault reports."""
import textwrap

import pytest

pytest.importorskip("hypothesis")

from assay.core import load_suite, run  # noqa: E402


def _suite(tmp_path, cases_yaml, target_code, props_code):
    import sys
    for m in ("tgt", "props"):          # each test writes its own module under the same name
        sys.modules.pop(m, None)
    sys.path[:] = [p for p in sys.path if "pytest-of" not in p]
    (tmp_path / "suite.yaml").write_text("name: t\ntarget: {type: python, path: ., callable: tgt:f}\n")
    (tmp_path / "tgt.py").write_text(textwrap.dedent(target_code))
    (tmp_path / "props.py").write_text(textwrap.dedent(props_code))
    (tmp_path / "cases").mkdir()
    (tmp_path / "cases" / "c.yaml").write_text(textwrap.dedent(cases_yaml))
    return load_suite(tmp_path)


CASE = """
cases:
  - id: t-l1-0001
    component: p
    level: L1
    input: {{generate: {{x: {{integers: [0, 1000]}}}}}}
    expected: {props}
    scorer: {{type: property, module: props, examples: 200, seed: 3}}
    threshold: 1.0
    source: synthetic
    privacy: public
"""
TARGET = """
def f(inp):
    x = inp["x"]
    if x == 999: raise ValueError("boom")
    return {"y": x * 2 if x < 37 else x * 2 + 1}
"""
PROPS = """
def doubles(inp, out):
    return out["y"] == inp["x"] * 2 or "y is not 2x"
def non_negative(inp, out):
    assert out["y"] >= 0, "negative"
def grows(inp, out, call):
    return call({"x": inp["x"] + 1})["y"] > out["y"]
"""


def test_holding_properties_pass(tmp_path):
    s = _suite(tmp_path, CASE.format(props="[non_negative, grows]"), "def f(i): return {'y': i['x'] * 2}", PROPS)
    recs, _ = run(s, "fast", tmp_path / "o")
    assert recs[0]["status"] == "pass" and recs[0]["score"] == 1.0
    assert not (tmp_path / "o" / "faults").exists()


def test_broken_property_is_shrunk_and_reported(tmp_path):
    s = _suite(tmp_path, CASE.format(props="[doubles]"), TARGET.replace("x == 999", "False"), PROPS)
    recs, _ = run(s, "fast", tmp_path / "o")
    r = recs[0]
    assert r["status"] == "fail" and r["score"] == 0.5          # no_crash held, doubles broke
    assert '{"x": 37}' in r["detail"]                            # smallest failing input, not a random one
    report = (tmp_path / "o" / "faults" / "t-l1-0001--doubles.md").read_text()
    assert '"x": 37' in report and "a person, not the agent" in report


def test_crash_is_found_by_no_crash(tmp_path):
    s = _suite(tmp_path, CASE.format(props="[non_negative]"), TARGET, PROPS)
    s.cases[0]["input"]["generate"]["x"] = {"integers": [990, 1000]}
    recs, _ = run(s, "fast", tmp_path / "o")
    assert recs[0]["status"] == "fail" and "no_crash broken by" in recs[0]["detail"] and "999" in recs[0]["detail"]


def test_missing_property_fails(tmp_path):
    s = _suite(tmp_path, CASE.format(props="[nope]"), "def f(i): return {'y': 1}", PROPS)
    recs, _ = run(s, "fast", tmp_path / "o")
    assert recs[0]["status"] == "fail" and "property not found" in recs[0]["detail"]


def test_same_seed_same_result(tmp_path):
    s = _suite(tmp_path, CASE.format(props="[doubles]"), TARGET.replace("x == 999", "False"), PROPS)
    a = run(s, "fast", tmp_path / "a")[0][0]["detail"]
    b = run(s, "fast", tmp_path / "b")[0][0]["detail"]
    assert a == b


def test_property_case_needs_generate(tmp_path):
    bad = CASE.format(props="[doubles]").replace("{generate: {x: {integers: [0, 1000]}}}", "{x: 1}")
    s = _suite(tmp_path, bad, "def f(i): return {}", PROPS)
    assert s.errors and "needs input.generate" in s.errors[0]


def test_strategy_spec_keywords(tmp_path):
    from hypothesis import given, settings
    from assay.properties import build
    strat = build({"d": {"dates": ["2026-01-01", "2026-12-31"]}, "l": {"lists": {"of": {"booleans": True}, "max": 3}},
                   "o": {"optional": {"sampled_from": ["a"]}}, "k": "fixed", "n": {"dict": {"integers": 5}}}, tmp_path)

    @settings(max_examples=30, database=None)
    @given(strat)
    def t(v):
        assert v["d"].startswith("2026-") and len(v["l"]) <= 3 and v["o"] in (None, "a")
        assert v["k"] == "fixed" and v["n"] == {"integers": 5}
    t()
