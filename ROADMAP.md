# Assay Roadmap: building the framework itself

| Phase | Scope | Gate (done when) | Status | Model |
|---|---|---|---|---|
| **1. Foundation** | Spec, templates, schema, 9 reference plans, setup skill | Levels/gates accepted; open decisions settled | ✅ 2026-12-13 | Opus |
| **2. Runner + scorers** | CLI, targets, scorer library, JSONL + summary, schema + privacy validation, 3 pilot suites | 3 suites give correct pass/fail, proven both ways (clean passes, planted faults fail) | ✅ 2026-12-13, see `docs/gates/phase-2.md` | Sonnet build, Opus review |
| **3. Model selection + benchmarks** | `rubric_judge` with calibration; cheapest-first model sweep; ModelWatch hook; confirm external benchmarks | MANIFEST + diary each have a recorded model choice backed by scores | 🟡 code done 2026-12-13 (judge, calibration, sweep, 6 providers; tested offline). Gate needs real runs on your machine: no API access from the build sandbox | Sonnet; Haiku for bulk runs |
| **4. Pilots to E2** | Connect the 3 pilot suites to real code/data in their repos; grow cases | Kestrel, Nibble N Pop, SAL Ops reach E2 with dated gate reviews | ⬜ can run alongside Phase 3 | Sonnet per project |
| **5. Automation** | Fast tier at session close and pre-deploy; standard weekly; results card on SAMO Lab; lessons→cases drift check | Runs without manual steps for 4 weeks | 🟡 `assay lessons` drift check built 2026-12-13; scheduling and SAMO Lab card to do | Sonnet; Haiku for summaries |
| **6. Public release** | Synthetic-only cases, docs polish | A fresh user sets up evals from the README alone | ⬜ | Sonnet; Opus final review |

## Decisions (settled 2026-12-13)
| Decision | Choice |
|---|---|
| Name | Assay |
| ModelWatch | Model-selection back end (option A) |
| Licence | MIT |
| Repo | `n8nshaukat/assay` (public); private suites stay in each project repo |
| Pilots | Kestrel rules · Nibble N Pop pricing · SAL Ops incidents |
| Runner language | Python |

## To close Phase 3 (on Sumang/AliZen)
1. Diary: export 10–15 past drafts, label each pass/fail against the voice rubric, run `assay calibrate`, then `assay sweep` for the writer model.
2. MANIFEST: 20 labelled pages as an L2 set; `assay sweep` with local + Anthropic rows only if manuals are client-confidential.
3. Confirm the external benchmarks listed in COVERAGE.md.

## Open items carried into Phase 4
- **Kestrel R4:** confirm "25% buyback" means buy back when cost to close ≤ 25% of the credit received (75% captured).
- **Nibble N Pop:** replace `menu.sample.yaml` with the real menu; confirm the delivery window (≥ 7 days before the festive day) and cut-off rule.
- **SAL Ops:** set `lessons_baseline.json` to the current LL count after the first real run; set `SAL_APPS_SCRIPT_URL` and `SAL_CREW005_CERTS_URL` locally.
