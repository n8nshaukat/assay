"""Rubric judge (L3) and calibration.

A judge's score counts only when a calibration record shows that the judge model agrees with
the user's own labels on at least `min_agreement` of the labelled cases (FRAMEWORK §2).
"""
from __future__ import annotations

import json
import re
from pathlib import Path

import yaml

from . import providers

PROMPT = """You are grading one output against a rubric. Be strict and literal.

RUBRIC CRITERIA (score each 1-5):
{criteria}

HARD FAILS (if any applies, list it):
{hard_fails}

{context}OUTPUT TO GRADE:
<<<
{output}
>>>

Reply with JSON only, no prose:
{{"scores": {{{score_keys}}}, "hard_fails": [], "reason": "<one sentence>"}}"""


def load_rubric(ref, suite_dir: Path) -> dict:
    if isinstance(ref, dict):
        return ref
    return yaml.safe_load((suite_dir / ref).read_text())


def calibration_path(suite_dir: Path, rubric_id: str) -> Path:
    return suite_dir / "results" / f"calibration-{rubric_id}.json"


def _parse(text: str) -> dict:
    m = re.search(r"\{.*\}", text, re.S)
    if not m:
        raise ValueError(f"judge returned no JSON: {text[:120]!r}")
    return json.loads(m.group(0))


def grade(rubric: dict, output, judge: dict, context: str | None = None) -> tuple[float, str, dict]:
    """Returns (score 0..1, detail, raw verdict). score = weighted mean / 5; any hard fail -> 0."""
    crit = rubric["criteria"]
    prompt = PROMPT.format(
        criteria="\n".join(f"- {c['name']} (weight {c.get('weight', 1)}): PASS looks like: {c['pass_looks_like']} | "
                           f"FAIL looks like: {c['fail_looks_like']}" for c in crit),
        hard_fails="\n".join(f"- {h}" for h in rubric.get("hard_fails", [])) or "- none",
        context=f"CONTEXT / SOURCE MATERIAL:\n<<<\n{context}\n>>>\n\n" if context else "",
        output=output if isinstance(output, str) else json.dumps(output, ensure_ascii=False, indent=1),
        score_keys=", ".join(f'"{c["name"]}": 0' for c in crit),
    )
    r = providers.complete(judge["provider"], judge["model"], prompt, max_tokens=400)
    v = _parse(r["text"])
    if v.get("hard_fails"):
        return 0.0, f"hard fail: {v['hard_fails']}; {v.get('reason', '')}", v
    tot = sum(c.get("weight", 1) for c in crit)
    mean = sum(float(v["scores"][c["name"]]) * c.get("weight", 1) for c in crit) / tot
    return round(mean / 5, 4), f"judge {judge['model']}: {v.get('reason', '')}", v


def judge_scorer(output, expected, cfg):
    """Scorer entry point. cfg carries _suite_dir, _judge, _model_under_test, rubric, context."""
    judge = cfg.get("judge") or cfg.get("_judge")
    if not judge:
        return None, "no judge configured (suite.yaml `judge:` or scorer.judge)"
    suite_dir: Path = cfg["_suite_dir"]
    rubric = load_rubric(cfg["rubric"], suite_dir)
    mut = cfg.get("_model_under_test")
    if mut and mut == judge["model"]:
        return None, f"judge model {judge['model']} is the model under test; use a different judge"
    cal_file = calibration_path(suite_dir, rubric["id"])
    min_agree = rubric.get("judge", {}).get("calibration", {}).get("min_agreement", 0.8)
    if not cfg.get("_skip_calibration_check"):
        if not cal_file.exists():
            return None, f"judge not calibrated: run `assay calibrate` for rubric {rubric['id']}"
        cal = json.loads(cal_file.read_text())
        if cal.get("judge_model") != judge["model"] or cal.get("agreement", 0) < min_agree:
            return None, (f"judge {judge['model']} not calibrated for {rubric['id']} "
                          f"(record: {cal.get('judge_model')} at {cal.get('agreement')}; need {min_agree})")
    s, detail, _ = grade(rubric, output, judge, cfg.get("context"))   # errors propagate -> status "error"
    return s, detail
