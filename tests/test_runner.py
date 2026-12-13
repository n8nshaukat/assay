import json
from pathlib import Path
from assay.cli import main
from assay.core import load_suite, select

DEMO = Path(__file__).parent.parent / "examples" / "demo-suite"

def test_demo_suite_passes(tmp_path):
    assert main(["run", str(DEMO), "--tier", "full", "--out", str(tmp_path)]) == 0
    recs = [json.loads(l) for l in next(tmp_path.glob("*.jsonl")).read_text().splitlines()]
    assert len(recs) == 3 and all(r["pass"] for r in recs)
    assert (tmp_path / "latest.md").read_text().startswith("# demo-word-stats — PASS")

def test_fast_tier_keeps_incidents():
    ids = {c["id"] for c in select(load_suite(DEMO), "fast")}
    assert ids == {"demo-l1-0001", "demo-l1-0002"}

def test_failure_exit_code_and_privacy(tmp_path):
    suite = tmp_path / "s"; (suite / "cases").mkdir(parents=True)
    (suite / "suite.yaml").write_text("name: t\ntarget: {type: static}\n")
    (suite / "cases" / "c.yaml").write_text(
        "cases:\n"
        "  - {id: t-l1-0001, component: c, level: L1, input: {output: 2}, expected: 3, scorer: {type: exact}, threshold: 1, source: synthetic, privacy: private}\n"
        "  - {id: t-l1-0002, component: c, level: L1, input: {url: '${NOT_SET_VAR}'}, expected: 1, scorer: {type: exact}, threshold: 1, source: synthetic, privacy: public}\n")
    assert main(["run", str(suite), "--out", str(tmp_path / "o")]) == 1
    assert main(["validate", str(suite), "--public-only"]) == 2
    md = (tmp_path / "o" / "latest.md").read_text()
    assert "missing env: NOT_SET_VAR" in md

def test_schema_rejects_bad_id(tmp_path):
    suite = tmp_path / "s"; (suite / "cases").mkdir(parents=True)
    (suite / "suite.yaml").write_text("name: t\n")
    (suite / "cases" / "c.yaml").write_text("{id: BAD, component: c, level: L1, input: {}, expected: 1, scorer: {type: exact}, threshold: 1, source: synthetic, privacy: public}\n")
    assert main(["validate", str(suite)]) == 2
