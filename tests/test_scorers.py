from assay import scorers as s

def sc(out, exp, **cfg):
    return s.score(out, exp, {"type": cfg.pop("type"), **cfg}, {"latency_ms": 10, "cost_usd": 0.001})[0]

def test_exact_unordered():
    assert sc(["b", "a"], ["a", "b"], type="exact", unordered=True) == 1.0
    assert sc(["b", "a"], ["a", "b"], type="exact") == 0.0

def test_numeric_tol():
    assert sc(10.04, 10, type="numeric_tol", abs=0.05) == 1.0
    assert sc(11, 10, type="numeric_tol", pct=5) == 0.0
    assert sc({"a": 1, "b": 3}, {"a": 1, "b": 2}, type="numeric_tol") == 0.5

def test_set_f1_and_recall():
    assert sc(["a", "b"], ["a", "b", "c"], type="set_f1", metric="recall") == 2 / 3
    assert sc([], [], type="set_f1") == 1.0

def test_field_accuracy_weights():
    assert sc({"pn": "X", "qty": 2}, {"pn": "X", "qty": 3}, type="field_accuracy", weights={"pn": 3}) == 0.75

def test_field_path_and_regex_contains():
    assert sc({"r": {"t": "abc"}}, "^ab", type="regex", field="r.t") == 1.0
    assert sc("one two", ["one", "three"], type="contains") == 0.5

def test_schema_trace_budget_judge():
    assert sc({"v": 1}, {"type": "object", "required": ["v"]}, type="schema_valid") == 1.0
    assert sc({"trace": ["a", "b"]}, {"required": ["a", "b"], "forbidden": ["x"], "ordered": True}, type="trace_check") == 1.0
    assert sc({"trace": ["b", "a"]}, {"required": ["a", "b"], "ordered": True}, type="trace_check") < 1.0
    assert sc(None, 50, type="latency_ms") == 1.0
    assert s.score("x", {}, {"type": "rubric_judge"}, {})[0] is None
