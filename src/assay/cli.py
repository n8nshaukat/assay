"""assay CLI.

  assay validate SUITE [--public-only]
  assay run SUITE [--tier fast|standard|full] [--out DIR] [--case ID ...] [--public-only]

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
    a = p.parse_args(argv)

    suite = load_suite(a.suite)
    problems = list(suite.errors) + (check_privacy(suite) if a.public_only else [])
    if problems:
        print("Suite problems:", *problems, sep="\n  ", file=sys.stderr)
        return 2
    if a.cmd == "validate":
        print(f"OK: {len(suite.cases)} cases valid in {suite.dir.name}")
        return 0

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
