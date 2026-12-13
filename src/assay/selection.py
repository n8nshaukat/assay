"""Judge calibration and cheapest-first model selection (FRAMEWORK §2 and §6)."""
from __future__ import annotations

import datetime as dt
import json
import os
import urllib.request
from contextlib import contextmanager
from pathlib import Path

import yaml

from . import judge as J
from .core import Suite, _resolve_file, run, select, targets


# ---------------------------------------------------------------- calibration
def calibrate(suite: Suite, rubric_ref: str | None = None) -> dict:
    """Grade every labelled rubric_judge case and measure agreement with the user's labels."""
    judge = suite.config.get("judge")
    if not judge:
        raise SystemExit("suite.yaml needs `judge: {provider, model}` to calibrate")
    cases = [c for c in suite.cases if c["scorer"]["type"] == "rubric_judge" and c.get("label")
             and (rubric_ref is None or c["scorer"].get("rubric") == rubric_ref)]
    if not cases:
        raise SystemExit("no labelled rubric_judge cases (add `label: pass|fail` to cases)")
    by_rubric: dict[str, list] = {}
    for c in cases:
        by_rubric.setdefault(json.dumps(c["scorer"]["rubric"]), []).append(c)
    reports = {}
    for ref, group in by_rubric.items():
        rubric = J.load_rubric(json.loads(ref), suite.dir)
        need = rubric.get("judge", {}).get("calibration", {})
        rows, agree = [], 0
        for c in group:
            missing: set = set()
            payload = targets.interpolate(_resolve_file(c["input"], suite.dir), missing)
            target = c.get("target") or suite.config.get("target") or {"type": "static"}
            output = targets.call(target, payload, suite.dir, suite.config.get("timeout_s", 60))
            if isinstance(output, dict):
                output.pop("_meta", None)
            score, detail, _ = J.grade(rubric, output, judge, c["scorer"].get("context"))
            verdict = "pass" if score >= c["threshold"] else "fail"
            ok = verdict == c["label"]
            agree += ok
            rows.append({"case_id": c["id"], "label": c["label"], "judge": verdict, "score": score,
                         "agree": ok, "detail": detail})
        rec = {"rubric_id": rubric["id"], "judge_provider": judge["provider"], "judge_model": judge["model"],
               "n": len(group), "agreement": round(agree / len(group), 4),
               "min_agreement": need.get("min_agreement", 0.8), "recommended_n": need.get("labelled_cases", 15),
               "date": dt.date.today().isoformat(), "cases": rows}
        rec["calibrated"] = rec["agreement"] >= rec["min_agreement"]
        out = J.calibration_path(suite.dir, rubric["id"])
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(rec, indent=2))
        reports[rubric["id"]] = rec
    return reports


# ---------------------------------------------------------------- model sweep
def load_models(path: str | None, url: str | None) -> list[dict]:
    """models.yaml: `models: [{provider, model, price: {in, out}}]`, cheapest first.
    --models-url: ModelWatch (or any) endpoint returning the same list as JSON."""
    if url:
        with urllib.request.urlopen(url, timeout=30) as r:
            data = json.loads(r.read().decode())
    else:
        data = yaml.safe_load(Path(path).read_text())
    models = data["models"] if isinstance(data, dict) else data
    return [m for m in models if m.get("enabled", True)]


@contextmanager
def _model_env(m: dict):
    keys = {"ASSAY_PROVIDER": m["provider"], "ASSAY_MODEL": m["model"],
            "ASSAY_PRICE": json.dumps(m["price"]) if m.get("price") is not None else None}
    old = {k: os.environ.get(k) for k in keys}
    try:
        for k, v in keys.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
        yield
    finally:
        for k, v in old.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v


def sweep(suite: Suite, models: list[dict], tier: str = "standard", stop_at_first: bool = True) -> dict:
    sel = suite.config.get("selection", {})
    min_pass = sel.get("min_pass_rate", 1.0)
    max_cost = sel.get("max_cost_usd")
    rows, chosen = [], None
    n_cases = len(select(suite, tier))
    for m in models:
        with _model_env(m):
            recs, md = run(suite, tier, suite.dir / "results" / "sweep" / f"{m['provider']}-{m['model']}".replace("/", "_").replace(":", "_"))
        scored = [r for r in recs if r["status"] in ("pass", "fail", "error")]
        passes = sum(r["status"] == "pass" for r in recs)
        rate = passes / len(scored) if scored else 0.0
        costs = [r["cost_usd"] for r in recs if r["cost_usd"] is not None]
        lat = [r["latency_ms"] for r in recs if r["latency_ms"] is not None]
        row = {"provider": m["provider"], "model": m["model"], "cases": n_cases, "pass": passes,
               "pass_rate": round(rate, 4), "skipped": sum(r["status"] == "skipped" for r in recs),
               "cost_usd": round(sum(costs), 6) if costs else None,
               "mean_latency_ms": round(sum(lat) / len(lat), 1) if lat else None, "report": str(md)}
        row["meets"] = bool(scored) and rate >= min_pass and (max_cost is None or (row["cost_usd"] or 0) <= max_cost)
        rows.append(row)
        if row["meets"] and not chosen:
            chosen = row
            if stop_at_first:
                break
    result = {"suite": suite.config.get("name"), "tier": tier, "min_pass_rate": min_pass, "max_cost_usd": max_cost,
              "date": dt.date.today().isoformat(), "chosen": chosen, "tried": rows}
    out = suite.dir / "results"
    out.mkdir(parents=True, exist_ok=True)
    (out / "model-selection.json").write_text(json.dumps(result, indent=2))
    (out / "model-selection.md").write_text(_selection_md(result))
    return result


def _selection_md(r: dict) -> str:
    ch = r["chosen"]
    head = (f"**Chosen: `{ch['provider']}/{ch['model']}`** (pass rate {ch['pass_rate']:.0%}, cost {ch['cost_usd']})"
            if ch else "**No model met the bar.** Widen the list, fix the prompt/code, or revisit the threshold.")
    lines = [f"# Model selection: {r['suite']}: {r['date']}", "",
             f"Tier `{r['tier']}` · bar: pass rate ≥ {r['min_pass_rate']:.0%}"
             + (f", cost ≤ ${r['max_cost_usd']}" if r["max_cost_usd"] is not None else ""), "", head, "",
             "| # | Provider / model | Pass | Rate | Skipped | Cost USD | Mean latency ms | Meets |",
             "|---|---|---|---|---|---|---|---|"]
    for i, t in enumerate(r["tried"], 1):
        lines.append(f"| {i} | {t['provider']}/{t['model']} | {t['pass']}/{t['cases']} | {t['pass_rate']:.0%} | "
                     f"{t['skipped']} | {t['cost_usd'] if t['cost_usd'] is not None else '–'} | "
                     f"{t['mean_latency_ms'] if t['mean_latency_ms'] is not None else '–'} | {'✅' if t['meets'] else '❌'} |")
    lines += ["", "Copy the chosen row into the project's EVALS.md §5."]
    return "\n".join(lines) + "\n"
