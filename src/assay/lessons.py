"""Lessons -> cases drift check (FRAMEWORK.md §7).

Every lessons-learned entry should have at least one regression case. A case
links to a lesson by listing its id in `lessons:` (preferred), in `tags:`, or
by naming it in `description:`.

Lesson ids are found by pattern (default `LL-<digits>`) anywhere a line starts
an entry: a heading (`## LL-082 ...`), a list item (`- LL-082: ...`), a bold
label (`**LL-082**`) or a table row (`| LL-082 | ...`). Ids mentioned in the
body of another entry ("see LL-030") are not counted as entries.

Lessons that genuinely can't be tested (process notes, one-off setup) go in an
allow file, one id per line with an optional `# reason`. They are reported but
don't fail the check.
"""
from __future__ import annotations

import re
from datetime import date
from pathlib import Path

DEFAULT_PATTERN = r"LL-\d+"
_ENTRY_PREFIX = r"^\s*(?:#{1,6}\s*|[-*+]\s+|\d+[.)]\s+|\|\s*|\*\*|__)?\**\[?"


def _norm(lid: str) -> str:
    """LL-82 and LL-082 are the same lesson."""
    m = re.match(r"(.*?)(\d+)$", lid.strip())
    return f"{m.group(1).upper()}{int(m.group(2))}" if m else lid.strip().upper()


def parse_lessons(path: str | Path, pattern: str = DEFAULT_PATTERN) -> dict[str, str]:
    """Return {normalised id: first line of the entry} for entries in a lessons file."""
    entry = re.compile(_ENTRY_PREFIX + f"({pattern})", re.IGNORECASE)
    found: dict[str, str] = {}
    for line in Path(path).read_text(encoding="utf-8", errors="replace").splitlines():
        m = entry.match(line)
        if m:
            key = _norm(m.group(1))
            found.setdefault(key, line.strip()[:120])
    return found


def parse_allow(path: str | Path | None) -> dict[str, str]:
    if not path or not Path(path).exists():
        return {}
    out = {}
    for raw in Path(path).read_text(encoding="utf-8").splitlines():
        line, _, reason = raw.partition("#")
        if line.strip():
            out[_norm(line.strip())] = reason.strip()
    return out


def case_links(case: dict, pattern: str = DEFAULT_PATTERN) -> set[str]:
    rx = re.compile(pattern, re.IGNORECASE)
    links = {_norm(x) for x in case.get("lessons") or []}
    for t in case.get("tags") or []:
        links |= {_norm(x) for x in rx.findall(str(t))}
    links |= {_norm(x) for x in rx.findall(str(case.get("description") or ""))}
    return links


def check(suite, lessons_file, allow_file=None, pattern: str = DEFAULT_PATTERN) -> dict:
    lessons = parse_lessons(lessons_file, pattern)
    allow = parse_allow(allow_file)
    covered: dict[str, list[str]] = {}
    unknown: dict[str, list[str]] = {}
    for c in suite.cases:
        if c.get("status", "active") == "retired":
            continue
        for lid in case_links(c, pattern):
            (covered if lid in lessons else unknown).setdefault(lid, []).append(c["id"])
    missing = sorted((l for l in lessons if l not in covered and l not in allow), key=_sort)
    allowed = sorted((l for l in lessons if l not in covered and l in allow), key=_sort)
    return {
        "lessons": lessons,
        "covered": covered,
        "missing": missing,
        "allowed": {l: allow[l] for l in allowed},
        "unknown": unknown,
        "stale_allow": sorted((l for l in allow if l in covered or l not in lessons), key=_sort),
        "coverage": (len(covered) / len(lessons)) if lessons else 1.0,
    }


def _sort(lid: str):
    m = re.search(r"(\d+)$", lid)
    return (lid[: m.start()] if m else lid, int(m.group(1)) if m else 0)


def report_md(name: str, r: dict, lessons_file) -> str:
    n = len(r["lessons"])
    lines = [
        f"# Lessons drift: {name}: {date.today().isoformat()}",
        "",
        f"Lessons file: `{lessons_file}`",
        "",
        "| Check | Result |",
        "|---|---|",
        f"| Lessons found | {n} |",
        f"| Covered by a case | {len(r['covered'])} ({r['coverage']:.0%}) |",
        f"| Missing a case | {len(r['missing'])} |",
        f"| Allowed without a case | {len(r['allowed'])} |",
        f"| Cases pointing at an unknown lesson | {len(r['unknown'])} |",
        "",
    ]
    if r["missing"]:
        lines += ["## Missing a case (write one, or add to the allow file with a reason)", ""]
        lines += [f"- {r['lessons'][l]}" for l in r["missing"]] + [""]
    if r["unknown"]:
        lines += ["## Cases pointing at a lesson that isn't in the file", ""]
        lines += [f"- {l}: {', '.join(ids)}" for l, ids in sorted(r["unknown"].items(), key=lambda x: _sort(x[0]))] + [""]
    if r["stale_allow"]:
        lines += ["## Allow-file entries no longer needed", ""]
        lines += [f"- {l}" for l in r["stale_allow"]] + [""]
    return "\n".join(lines)
