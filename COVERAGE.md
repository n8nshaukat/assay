# Coverage: reference projects × build types

| Build type / eval concern | MANIFEST | SAL Ops | Kestrel | Hermes | Brain+Diary | Wayfarer | Nibble N Pop | ModelWatch | Insurance |
|---|---|---|---|---|---|---|---|---|---|
| Doc / OCR extraction (L2) | ● | ● | | | | | | | ● |
| Deterministic business rules (L1) | ● | ● | ● | | ● | | ● | | ● |
| Hard safety guards (L1) | | ● | ● | ● | ● | | ● | | |
| Generative quality, judged (L3) | | | ● | | ● | | ● | | ● |
| Multi-step / agent scenarios (L4) | ● | ● | | ● | | ● | ● | ● | |
| Live monitoring / drift (L5) | | ● | ● | ● | | ● | | ● | |
| Model selection | ● | ● | | ● | ● | | | ● | |
| Performance / latency budget | ● | | | | | ● | | | |
| Payments / multi-user public app | | | | | | | ● | | |
| Optimisation quality vs. reference | | | | | | ● | | | |
| Migration parity | | | | | | | | ● | |
| Non-code knowledge work | | | | | | | | | ● |

**Current maturity:** MANIFEST E1 · SAL Ops E1–2 · Kestrel E1 · Hermes E0–1 · Diary E1 / Brain E0 · Wayfarer E0 · Nibble N Pop E0 · ModelWatch E0 · Insurance E0.

**Pattern:** most projects are E1. They work, but nothing measures that they do. The biggest gains come from G0 (numbers for what "good" means) and turning incidents into cases. That's cheap and doesn't need a runner.

## Gaps and candidate benchmarks (confirm in ROADMAP Phase 3)

| Gap | Candidate reference | Use |
|---|---|---|
| Voice / real-time interaction | None in current projects | Defer until a voice project exists |
| Agent tool use | Published agent benchmarks (e.g. τ-bench) | Borrow the task/trace method for Hermes L4 |
| Route optimisation | Offline solver (e.g. OR-Tools) on the same stop-sets | Wayfarer quality baseline |
| Document extraction | Public document-understanding datasets | Sanity-check MANIFEST scorers before private labels |
| Public multi-user app with sign-in | Nibble N Pop partly; no sign-in flow yet | Add sign-in cases when SAMOverse Lab public/private split ships |
