import json, os
from pathlib import Path
from assay.cli import main
from assay.core import load_suite, run
from assay.selection import calibrate, load_models, sweep

EX = Path(__file__).parent.parent / "examples"


def test_sweep_picks_cheapest_passing(tmp_path):
    import shutil
    d = tmp_path / "s"; shutil.copytree(EX / "demo-sweep", d)
    r = sweep(load_suite(d), load_models(str(d / "models.yaml"), None))
    assert r["chosen"]["model"] == "upper"
    assert [t["model"] for t in r["tried"]] == ["lower", "upper"]        # stopped at first pass
    assert (d / "results" / "model-selection.md").read_text().count("✅") == 1
    assert "ASSAY_MODEL" not in os.environ                                # env restored


def test_sweep_all_and_no_winner(tmp_path):
    import shutil
    d = tmp_path / "s"; shutil.copytree(EX / "demo-sweep", d)
    (d / "m.yaml").write_text("models: [{provider: mock, model: lower}]\n")
    assert main(["sweep", str(d), "--models", str(d / "m.yaml")]) == 1


def test_uncalibrated_judge_is_skipped_then_blocked(tmp_path):
    import shutil
    d = tmp_path / "j"; shutil.copytree(EX / "demo-judge", d)
    recs, _ = run(load_suite(d), "full", tmp_path / "o")
    assert all(r["status"] == "skipped" and "not calibrated" in r["detail"] for r in recs)
    rep = calibrate(load_suite(d))["demo-voice"]
    assert rep["agreement"] < 0.8 and not rep["calibrated"]           # always-pass judge disagrees on the bad entry
    recs, _ = run(load_suite(d), "full", tmp_path / "o2")
    assert all(r["status"] == "skipped" for r in recs)                  # still blocked


def test_calibrated_judge_scores(tmp_path):
    import shutil
    d = tmp_path / "j"; shutil.copytree(EX / "demo-judge", d)
    (d / "cases" / "entries.yaml").write_text((d / "cases" / "entries.yaml").read_text().replace(
        "label: fail", "label: pass"))
    assert calibrate(load_suite(d))["demo-voice"]["calibrated"]
    recs, _ = run(load_suite(d), "full", tmp_path / "o")
    assert [r["status"] for r in recs] == ["pass"] * 3 and recs[0]["score"] == 0.9


def test_judge_cannot_grade_itself(tmp_path, monkeypatch):
    import shutil
    d = tmp_path / "j"; shutil.copytree(EX / "demo-judge", d)
    (d / "cases" / "entries.yaml").write_text((d / "cases" / "entries.yaml").read_text().replace("label: fail", "label: pass"))
    calibrate(load_suite(d))
    judge_model = load_suite(d).config["judge"]["model"]
    monkeypatch.setenv("ASSAY_MODEL", judge_model)
    recs, _ = run(load_suite(d), "full", tmp_path / "o")
    assert all("model under test" in r["detail"] for r in recs)


def test_llm_target_needs_model(tmp_path):
    recs, _ = run(load_suite(EX / "demo-sweep"), "standard", tmp_path / "o")
    assert all(r["status"] == "error" and "provider+model" in r["detail"] for r in recs)
