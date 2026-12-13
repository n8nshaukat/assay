"""assay CLI.

  assay validate SUITE [--public-only]
  assay run SUITE [--tier fast|standard|full] [--out DIR] [--case ID ...] [--public-only]
  assay calibrate SUITE [--rubric FILE]
  assay sweep SUITE (--models models.yaml | --models-url URL) [--tier standard] [--all]
  assay lessons SUITE --lessons LESSONS_LEARNED.md [--allow FILE] [--pattern REGEX]

Exit codes: 0 = all run cases passed (skips allowed) · 1 = any fail/error · 2 = invalid suite/privacy breach
"""
from __future__ import annotations

import argparse
import sys
from collections import Counter

from . import __version__
from .core import TIERS, check_privacy, load_suite, run


def main(argv=None) -> int:
    p = argparse.ArgumentParser(prog="assay", description="Assay evals runner")
    p.add_argument("--version", action="version", version=f"assay {__version__}")
    sub = p.add_subparsers(dest="cmd", required=True)
    v = sub.add_parser("validate", help="check cases against the schema")
    v.add_argument("suite")
    v.add_argument("--public-only", action="store_true", help="fail if any case is privacy: private")
    r = sub.add_parser("run", help="run a suite")
    r.add_argument("suite")
    r.add_argument("--tier", choices=list(TIERS), default="fast")
    r.add_argument("--out")
    r.add_argument("--case", action="append", dest="cases")
    r.add_argument("--public-only", action="store_true")
    cb = sub.add_parser("calibrate", help="measure judge agreement with your labels")
    cb.add_argument("suite")
    cb.add_argument("--rubric")
    sw = sub.add_parser("sweep", help="try models cheapest-first and pick the first that passes")
    sw.add_argument("suite")
    g = sw.add_mutually_exclusive_group(required=True)
    g.add_argument("--models")
    g.add_argument("--models-url", help="e.g. a ModelWatch endpoint returning the models list as JSON")
    sw.add_argument("--tier", choices=list(TIERS), default="standard")
    sw.add_argument("--all", action="store_true", help="try every model instead of stopping at the first pass")
    ls = sub.add_parser("lessons", help="flag lessons-learned entries that have no regression case")
    ls.add_argument("suite")
    ls.add_argument("--lessons", required=True, help="lessons-learned markdown file")
    ls.add_argument("--allow", help="ids allowed without a case, one per line, '# reason' optional")
    ls.add_argument("--pattern", default=r"LL-\d+", help="lesson id regex (default LL-<digits>)")
    a = p.parse_args(argv)

    suite = load_suite(a.suite)
    problems = list(suite.errors) + (check_privacy(suite) if getattr(a, "public_only", False) else [])
    if problems:
        print("Suite problems:", *problems, sep="\n  ", file=sys.stderr)
        return 2
    if a.cmd == "validate":
        print(f"OK: {len(suite.cases)} cases valid in {suite.dir.name}")
        return 0

    if a.cmd == "calibrate":
        from .selection import calibrate
        for rid, r in calibrate(suite, a.rubric).items():
            flag = "CALIBRATED" if r["calibrated"] else "NOT CALIBRATED"
            print(f"{rid}: {flag}: judge {r['judge_model']} agreed on {r['agreement']:.0%} of {r['n']} "
                  f"(need {r['min_agreement']:.0%}; recommended n={r['recommended_n']})")
            for row in r["cases"]:
                if not row["agree"]:
                    print(f"  disagree {row['case_id']}: you={row['label']} judge={row['judge']} ({row['score']})")
        return 0
    if a.cmd == "lessons":
        from .lessons import check, report_md
        r = check(suite, a.lessons, a.allow, a.pattern)
        out = suite.dir / "results"
        out.mkdir(exist_ok=True)
        (out / "lessons-drift.md").write_text(report_md(suite.config.get("name", suite.dir.name), r, a.lessons), encoding="utf-8")
        print(f"{len(r['lessons'])} lessons, {len(r['covered'])} covered ({r['coverage']:.0%}), "
              f"{len(r['missing'])} missing, {len(r['allowed'])} allowed, {len(r['unknown'])} unknown refs"
              f" -> {out / 'lessons-drift.md'}")
        for l in r["missing"]:
            print(f"  missing: {r['lessons'][l]}")
        for l, ids in r["unknown"].items():
            print(f"  unknown {l} in: {', '.join(ids)}")
        return 1 if r["missing"] else 0
    if a.cmd == "sweep":
        from .selection import load_models, sweep
        r = sweep(suite, load_models(a.models, a.models_url), a.tier, not a.all)
        for t in r["tried"]:
            print(f"  {'PASS' if t['meets'] else 'fail'} {t['provider']}/{t['model']}: {t['pass']}/{t['cases']} "
                  f"cost={t['cost_usd']} latency={t['mean_latency_ms']}")
        ch = r["chosen"]
        print(f"chosen: {ch['provider']}/{ch['model']}" if ch else "chosen: none met the bar",
              "->", suite.dir / "results" / "model-selection.md")
        return 0 if ch else 1

    records, md = run(suite, a.tier, a.out, a.cases)
    c = Counter(x["status"] for x in records)
    print(f"{suite.config.get('name', suite.dir.name)} [{a.tier}]: {c['pass']} pass, {c['fail']} fail, "
          f"{c['error']} error, {c['skipped']} skipped -> {md}")
    for x in records:
        if x["status"] in ("fail", "error"):
            print(f"  {x['status'].upper():5} {x['case_id']}: {x['detail'][:160]}")
    return 1 if (c["fail"] or c["error"]) else 0


if __name__ == "__main__":
    sys.exit(main())
