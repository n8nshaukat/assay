# SAL Operations — Eval Plan (reference)

| Field | Value |
|---|---|
| Build type | Business app: React + Netlify Functions + Apps Script + Sheets, Telegram bots, NL command centre, OCR |
| Current phase | Release, live internally; 7 modules described as ~99% complete |
| Eval maturity | **E1–E2** (heavy manual verification with logs; no automated suite on record) |
| Status source | Memory as of 2026-09; verify |

## 1. What "good" means
- No silent data loss in Sheets writes (the lost CREW-2026-005 certificates incident must never repeat)
- The smart matcher (crew ↔ certs ↔ courses) is correct on known mappings, and its fuzzy matches score above a set precision
- The NL Command Center turns requests into the right action, or asks before doing anything destructive
- The training ingest handles DOCX, PDF, email and URL sources
- Every Netlify function deploys and responds (no ESM/CommonJS regressions)

## 2. Components and risk

| Component | Risk | Impact | Levels |
|---|---|---|---|
| Netlify functions | ESM/CJS mismatch → 404s (recurring) | H | L0 |
| Sheets schema (wide `weekly_timesheets` vs normalised) | Writes to the wrong schema | H | L1 |
| Bulk processing | Records lost or overwritten | H | L1, L4 |
| Smart matcher / course match | Wrong cert or course mapping | H | L1, L2 |
| Training ingest | PDF text layer returns 0 rows (open) | M | L2 |
| Training Planner (4 options, cost multipliers) | Wrong dates or costs | M | L1 |
| Command Center / admin bot | Wrong action, or acts without confirming | H | L2, L4 |
| CV/cert OCR | Field errors | M | L2 |

## 3. Eval inventory (target)

| Prefix | Component | Level | Scorer | Cases | Threshold |
|---|---|---|---|---|---|
| salops-l0 | Every function responds | L0 | pass/fail | 1 per function | 100% |
| salops-l1 | Schema, planner, matcher rules | L1 | exact / numeric_tol | 60 | 100% |
| salops-l2 | Course-name matching | L2 | set_f1 | 100 (from course_match_cache) | ≥ 0.95 precision |
| salops-l2 | Training ingest per format | L2 | field_accuracy | 10 per format | 0.95 |
| salops-l2 | NL command → intent + params | L2 | exact | 50 | 0.95 |
| salops-l4 | Bulk cert upload round-trip | L4 | trace_check | 5 | 100%, zero loss |

## 4. Gates

| Gate | Meaning here | Status |
|---|---|---|
| G0 | Criteria above agreed | 🟡 implicit in REAL_DATA_VERIFICATION_CHECKLIST |
| G1 | Modules work on happy path | ✅ |
| G2 | L1 + incident cases automated | ⬜ (manual log checks today) |
| G3 | L0 smoke on every deploy; L4 bulk round-trip; destructive commands need confirmation | ⬜ |
| G4 | Daily smoke + Sheets integrity check, alerts via the admin bot | ⬜ |

## 6. Path to end state
The app runs before its evals exist, so this is **backfill**: turn LESSONS_LEARNED_MASTER into incident cases first (E2), then add an L0 smoke run as a pre-deploy check (E3), then nightly integrity checks (E4). Write new features (Master Timesheet Generator, monthly aggregation, batch payments) **G0-first**.

## 7. Reusable blocks
- **course_match_cache + fuzzy fallback** → any name-matching job (MANIFEST parts to suppliers, Nibble N Pop menu items)
- **Pre-deploy function smoke** → Nibble N Pop, SAMOverse workers

## 8. Next 3 eval actions
1. Convert LESSONS_LEARNED_MASTER into roughly 15 incident cases.
2. Build L0 smoke covering every Netlify function.
3. Export 100 confirmed course matches as the L2 matcher set.
