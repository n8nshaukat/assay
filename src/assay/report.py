"""Markdown run summary."""
from __future__ import annotations

from collections import Counter, defaultdict


def summary_md(suite, records, tier, run_id, sha) -> str:
    name = suite.config.get("name", suite.dir.name)
    c = Counter(r["status"] for r in records)
    verdict = "PASS" if not (c["fail"] or c["error"]) and c["pass"] else ("FAIL" if (c["fail"] or c["error"]) else "NO RESULTS")
    lines = [
        f"# {name} — {verdict}",
        "",
        f"Run `{run_id}` · tier **{tier}** · commit `{sha or 'n/a'}`",
        "",
        f"**{c['pass']} pass · {c['fail']} fail · {c['error']} error · {c['skipped']} skipped** of {len(records)}",
        "",
        "| Level | Component | Pass | Fail | Error | Skipped | Mean score |",
        "|---|---|---|---|---|---|---|",
    ]
    groups = defaultdict(list)
    for r in records:
        groups[(r["level"], r["component"])].append(r)
    for (lvl, comp), rs in sorted(groups.items()):
        cc = Counter(r["status"] for r in rs)
        scores = [r["score"] for r in rs if r["score"] is not None]
        mean = f"{sum(scores) / len(scores):.3f}" if scores else "–"
        lines.append(f"| {lvl} | {comp} | {cc['pass']} | {cc['fail']} | {cc['error']} | {cc['skipped']} | {mean} |")
    bad = [r for r in records if r["status"] in ("fail", "error")]
    if bad:
        lines += ["", "## Failures and errors", "", "| Case | Status | Score | Detail |", "|---|---|---|---|"]
        lines += [f"| {r['case_id']} | {r['status']} | {r['score'] if r['score'] is not None else '–'} | "
                  f"{(r['detail'] or '').replace('|', '/')[:200]} |" for r in bad]
    skipped = [r for r in records if r["status"] == "skipped"]
    if skipped:
        lines += ["", "## Skipped", ""] + [f"- {r['case_id']}: {r['detail']}" for r in skipped]
    return "\n".join(lines) + "\n"
