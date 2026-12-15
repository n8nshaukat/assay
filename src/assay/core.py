"""Load suites, validate cases, run them, write results."""
from __future__ import annotations

import datetime as dt
import json
import os
import subprocess
import time
import uuid
from dataclasses import dataclass, field
from importlib import resources
from pathlib import Path

import jsonschema
import yaml

from . import scorers, targets

TIERS = {
    "fast": {"levels": {"L0", "L1"}, "incident_always": True},
    "standard": {"levels": {"L0", "L1", "L2"}, "incident_always": True},
    "full": {"levels": {"L0", "L1", "L2", "L3", "L4", "L5"}, "incident_always": True},
}


def _schema():
    return json.loads(resources.files("assay").joinpath("schema.json").read_text())


@dataclass
class Suite:
    dir: Path
    config: dict
    cases: list = field(default_factory=list)
    errors: list = field(default_factory=list)


def _jsonable(o):
    if isinstance(o, (dt.date, dt.datetime)):
        return o.isoformat()
    if isinstance(o, dict):
        return {k: _jsonable(v) for k, v in o.items()}
    if isinstance(o, list):
        return [_jsonable(v) for v in o]
    return o


def load_suite(path: str | Path) -> Suite:
    d = Path(path).resolve()
    cfg_file = d / "suite.yaml"
    if not cfg_file.exists():
        raise FileNotFoundError(f"no suite.yaml in {d}")
    suite = Suite(d, yaml.safe_load(cfg_file.read_text()) or {})
    schema = _schema()
    seen = set()
    for f in sorted((d / "cases").glob("**/*.y*ml")):
        doc = yaml.safe_load(f.read_text()) or {}
        items = doc.get("cases", [doc]) if isinstance(doc, dict) else doc
        for c in items:
            c = _jsonable(c)
            c["_file"] = str(f.relative_to(d))
            try:
                jsonschema.validate({k: v for k, v in c.items() if not k.startswith("_")}, schema)
            except jsonschema.ValidationError as e:
                suite.errors.append(f"{c.get('id', '?')} ({c['_file']}): {e.message}")
                continue
            if c["scorer"]["type"] == "property" and not (
                    isinstance(c["input"].get("generate"), (dict, list)) and c["scorer"].get("module")
                    and c["expected"]):
                suite.errors.append(f"{c['id']} ({c['_file']}): property case needs input.generate, "
                                    "scorer.module and expected: [property names]")
                continue
            if c["id"] in seen:
                suite.errors.append(f"duplicate id {c['id']}")
                continue
            seen.add(c["id"])
            suite.cases.append(c)
    return suite


def check_privacy(suite: Suite) -> list[str]:
    return [f"{c['id']} is privacy: private" for c in suite.cases if c["privacy"] == "private"]


def select(suite: Suite, tier: str, case_ids: list[str] | None = None) -> list[dict]:
    t = TIERS[tier]
    out = []
    for c in suite.cases:
        if c.get("status", "active") != "active":
            continue
        if case_ids and c["id"] not in case_ids:
            continue
        if c["level"] in t["levels"] or (t["incident_always"] and c["source"] == "incident"):
            out.append(c)
    return out


def _resolve_file(value, suite_dir: Path):
    if isinstance(value, dict) and set(value) == {"file"}:
        p = suite_dir / value["file"]
        text = p.read_text()
        return yaml.safe_load(text) if p.suffix in (".yaml", ".yml", ".json") else text
    return value


def _git_sha(d: Path) -> str | None:
    try:
        return subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=d, capture_output=True,
                              text=True, timeout=5).stdout.strip() or None
    except Exception:
        return None


def run_case(case: dict, suite: Suite, run_id: str, sha: str | None) -> dict:
    target = case.get("target") or suite.config.get("target")
    timeout = suite.config.get("timeout_s", 60)
    rec = {"case_id": case["id"], "run_id": run_id, "level": case["level"], "component": case["component"],
           "source": case["source"], "threshold": case["threshold"], "model": None, "provider": None,
           "score": None, "pass": None, "status": None, "latency_ms": None, "cost_usd": None, "detail": "",
           "timestamp": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"), "git_sha": sha}
    missing: set = set()
    payload = targets.interpolate(_resolve_file(case["input"], suite.dir), missing)
    target = targets.interpolate(target, missing) if target else None
    if missing:
        rec.update(status="skipped", detail="missing env: " + ", ".join(sorted(missing)))
        return rec
    if not target:
        rec.update(status="error", detail="no target defined in suite.yaml or case")
        return rec
    if case["scorer"]["type"] == "property":
        return _run_property(case, suite, target, timeout, rec)
    t0 = time.perf_counter()
    try:
        output = targets.call(target, payload, suite.dir, timeout)
    except Exception as e:  # system under test failed: that is an error, not a skip
        rec.update(status="error", **{"pass": False}, latency_ms=round((time.perf_counter() - t0) * 1000, 1),
                   detail=f"{type(e).__name__}: {e}")
        return rec
    rec["latency_ms"] = round((time.perf_counter() - t0) * 1000, 1)
    if isinstance(output, dict) and "_meta" in output:
        meta = output.pop("_meta") or {}
        rec.update({k: meta.get(k) for k in ("model", "provider", "cost_usd")})
    expected = _resolve_file(case["expected"], suite.dir)
    measured = {"latency_ms": rec["latency_ms"], "cost_usd": rec["cost_usd"]}
    ctx = {"_suite_dir": suite.dir, "_judge": suite.config.get("judge"),
           "_model_under_test": rec["model"] or os.environ.get("ASSAY_MODEL")}
    try:
        s, detail = scorers.score(output, expected, case["scorer"], measured, ctx)
    except Exception as e:
        rec.update(status="error", **{"pass": False}, detail=f"scorer {case['scorer']['type']}: {type(e).__name__}: {e}")
        return rec
    if s is None:
        rec.update(status="skipped", detail=detail)
        return rec
    passed = s >= case["threshold"]
    for kind, limit in (case.get("budgets") or {}).items():
        val = measured.get(kind)
        if val is not None and val > limit:
            passed = False
            detail = (detail + "; " if detail else "") + f"{kind} {val} over budget {limit}"
    rec.update(score=round(s, 4), **{"pass": passed}, status="pass" if passed else "fail", detail=detail)
    return rec


def _run_property(case, suite, target, timeout, rec) -> dict:
    from .properties import run_property_case
    t0 = time.perf_counter()
    s, detail, faults = run_property_case(case, suite.dir, lambda inp: targets.call(target, inp, suite.dir, timeout))
    rec["latency_ms"] = round((time.perf_counter() - t0) * 1000, 1)
    if s is None:
        rec.update(status="skipped", detail=detail)
        return rec
    passed = s >= case["threshold"]
    rec.update(score=round(s, 4), **{"pass": passed}, status="pass" if passed else "fail", detail=detail,
               _faults=faults)
    return rec


def run(suite: Suite, tier: str = "fast", out_dir: str | Path | None = None,
        case_ids: list[str] | None = None) -> tuple[list[dict], Path]:
    run_id = dt.datetime.now().strftime("%Y%m%d-%H%M%S") + "-" + uuid.uuid4().hex[:4]
    sha = _git_sha(suite.dir)
    records = [run_case(c, suite, run_id, sha) for c in select(suite, tier, case_ids)]
    out = Path(out_dir) if out_dir else suite.dir / "results"
    out.mkdir(parents=True, exist_ok=True)
    faults = [(r["case_id"], r.pop("_faults")) for r in records if "_faults" in r]
    if any(fs for _, fs in faults):
        from .properties import fault_report
        fdir = out / "faults"
        fdir.mkdir(exist_ok=True)
        cases = {c["id"]: c for c in suite.cases}
        for cid, fs in faults:
            for f in fs:
                (fdir / f"{cid}--{f['property']}.md").write_text(fault_report(cases[cid], f, run_id, sha))
    (out / f"{run_id}.jsonl").write_text("".join(json.dumps(r) + "\n" for r in records))
    from .report import summary_md
    md = summary_md(suite, records, tier, run_id, sha)
    (out / f"{run_id}.md").write_text(md)
    (out / "latest.md").write_text(md)
    return records, out / f"{run_id}.md"
