from pathlib import Path

from assay.cli import main
from assay.core import load_suite
from assay.lessons import check, parse_lessons

LESSONS = """# Lessons learned
## LL-025 Netlify function must be CommonJS
Body text that mentions LL-099 in passing (not an entry).
- LL-026: CORS boundary, see LL-025
| LL-27 | Date written as text | fixed |
**LL-030** Apps Script routes must be registered
### LL-031 Setup note, can't be tested
"""


def _suite(tmp: Path) -> Path:
    d = tmp / "suite"
    (d / "cases").mkdir(parents=True)
    (d / "suite.yaml").write_text("name: drift-test\ntarget: {type: python, ref: none:none}\n")
    (d / "cases" / "c.yaml").write_text(
        "cases:\n"
        "  - {id: t-l1-0001, component: x, level: L1, input: {}, expected: 1, scorer: {type: exact}, threshold: 1.0, source: incident, privacy: public, lessons: [LL-025]}\n"
        "  - {id: t-l1-0002, component: x, level: L1, input: {}, expected: 1, scorer: {type: exact}, threshold: 1.0, source: incident, privacy: public, tags: [ll-026]}\n"
        "  - {id: t-l1-0003, component: x, level: L1, input: {}, expected: 1, scorer: {type: exact}, threshold: 1.0, source: incident, privacy: public, description: 'Guards LL-027'}\n"
        "  - {id: t-l1-0004, component: x, level: L1, input: {}, expected: 1, scorer: {type: exact}, threshold: 1.0, source: incident, privacy: public, lessons: [LL-200]}\n"
        "  - {id: t-l1-0005, component: x, level: L1, input: {}, expected: 1, scorer: {type: exact}, threshold: 1.0, source: incident, privacy: public, lessons: [LL-030], status: retired, retired_reason: old}\n"
    )
    (tmp / "LESSONS.md").write_text(LESSONS)
    return d


def test_parse_entries_only(tmp_path):
    (tmp_path / "L.md").write_text(LESSONS)
    ids = parse_lessons(tmp_path / "L.md")
    assert set(ids) == {"LL-25", "LL-26", "LL-27", "LL-30", "LL-31"}  # LL-099 is a mention, not an entry


def test_check_links_and_gaps(tmp_path):
    d = _suite(tmp_path)
    r = check(load_suite(d), tmp_path / "LESSONS.md")
    assert set(r["covered"]) == {"LL-25", "LL-26", "LL-27"}  # lessons:, tags (any case), description; LL-27 == LL-027
    assert r["missing"] == ["LL-30", "LL-31"]  # retired case doesn't count
    assert set(r["unknown"]) == {"LL-200"}


def test_cli_allow_file_and_exit_codes(tmp_path):
    d = _suite(tmp_path)
    assert main(["lessons", str(d), "--lessons", str(tmp_path / "LESSONS.md")]) == 1
    (tmp_path / "allow.txt").write_text("LL-030  # covered by a manual check\nLL-031 # setup note\n")
    assert main(["lessons", str(d), "--lessons", str(tmp_path / "LESSONS.md"), "--allow", str(tmp_path / "allow.txt")]) == 0
    assert (d / "results" / "lessons-drift.md").exists()
