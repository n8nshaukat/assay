# Assay Framework Spec — v0.2

## 1. Core model

Every project is evaluated on two axes:

- **Eval levels**: *what kind* of check it is (L0–L5)
- **Phase gates**: *when* the check has to pass (G0–G4)

A project's **eval maturity** (E0–E4) is the highest gate it has passed with evidence.

---

## 2. Eval levels: what is checked

| Level | Name | Checks | Scorer type | Typical cost |
|---|---|---|---|---|
| **L0** | Smoke | Builds, deploys, endpoints respond, cron fires | pass/fail | seconds, free |
| **L1** | Functional | Deterministic logic is correct (pricing, dates, rules, schema) | exact / numeric tolerance | seconds, free |
| **L2** | Golden set | AI/extraction output vs. labelled expected output | field accuracy, precision/recall, F1 | minutes, model tokens |
| **L3** | Judged | Generative quality (style, synthesis, advice) vs. rubric | rubric + LLM judge, calibrated to your labels | minutes, judge tokens |
| **L4** | Scenario | Multi-step task succeeds end-to-end (agent task, checkout, ingest→plan) | task success + step trace | minutes–hours |
| **L5** | Live | Production behaviour over time: drift, failure rate, user feedback | metric thresholds + alerts | continuous |

**Rules**
- Go as low as possible: if L1 can catch it, don't use L3.
- L1 has two forms: example cases (input → expected) and property cases (a rule that holds for every generated input). Example cases pin known answers; property cases find the inputs you didn't think of. Deterministic cores (pricing, rules engines, geometry, schemas) should have both by G2.
- An L3 judge must be a different model from the one under test, and must agree with your own labels on at least 80% of a 10–20 case calibration set before its scores count.
- L4 scenarios record the step trace so a failure can be narrowed down to the L1/L2 component behind it.

---

## 3. Phase gates: when checks must pass

| Gate | Phase exit | Required evidence | Maturity reached |
|---|---|---|---|
| **G0 Define** | Before build | EVALS.md §1–4 written: what good means, risks, the levels needed, thresholds | **E0** |
| **G1 Prototype** | Works on happy path | L0 passing; 10–20 L1/L2 cases, mostly from real inputs | **E1** |
| **G2 MVP** | Usable by you | L1 suite covers core rules (example + property cases for deterministic cores); L2 ≥ 50 cases with thresholds met; known bugs added as regression cases | **E2** |
| **G3 Release** | Usable by others / unattended | L4 scenarios pass; suite runs automatically (CI or schedule); safety/privacy cases pass | **E3** |
| **G4 Operate** | Running in steady state | L5 monitoring live; failures flow back into L2/L4 sets; periodic model re-selection | **E4** |

A gate is **met** only with a dated run result. "It worked when I tried it" counts as G1 at most.

Status markers used in eval plans: ✅ met · 🟡 partial · ⬜ not started · ⛔ blocked.

---

## 4. Eval case format

One YAML file per case, or a list of cases per file (see `templates/eval-case.yaml`, `schema/eval-case.schema.json`).

Required fields: `id`, `component`, `level`, `input`, `expected`, `scorer`, `threshold`, `source`, `privacy`.

- `source`: `incident` (from a real bug or lesson), `real` (real data), `synthetic`, or `benchmark`
- `privacy`: `public` (fine for the open repo) or `private` (stays in the project's private repo)
- Cases are **append-only**. To retire one, set `status: retired` and add a reason. Don't delete it.

---

## 5. Scorers (implemented in `src/assay/scorers.py`)

| Scorer | Use |
|---|---|
| `exact` | IDs, enums, booleans |
| `numeric_tol` | Prices, Greeks, distances (absolute or % tolerance) |
| `set_f1` | Extracted lists: parts, courses, clauses |
| `field_accuracy` | Structured records: fraction of fields correct, with per-field weights |
| `regex` / `contains` | Format and must-include checks |
| `schema_valid` | JSON/Sheets row matches its schema |
| `rubric_judge` | L3; uses a `rubric.yaml` |
| `trace_check` | L4; a required step happened or a forbidden step didn't |
| `latency_ms` / `cost_usd` | Non-functional budgets, attachable to any case |
| `property` | L1/L2; a rule checked over hundreds of generated inputs, failures shrunk to the smallest case and written as fault reports (`src/assay/properties.py`, optional Hypothesis extra) |

Every result records: `case_id, run_id, model, provider, score, pass, latency_ms, cost_usd, timestamp, git_sha`.

---

## 6. Evals choose the model

This turns the model-matching preference into a repeatable process:

1. For each AI component, keep a **model-selection set**: 20–50 L2/L3 cases.
2. Run candidate models cheapest-first: local → free (from ModelWatch) → Haiku → Sonnet → Opus.
3. Pick the **cheapest model that meets the threshold** and record it in EVALS.md §5.
4. Re-run when a new model appears (ModelWatch can trigger this) or when L5 shows drift.

**Decided:** ModelWatch is the model-selection back end. It keeps the model catalogue and its generic Tier 0–3 funnel, and runs a project's selection set (Assay case format) on request. Assay owns the cases, scorers and gates.

---

## 7. Lessons → regression loop

```
bug/incident → lessons-learned entry → regression case (source: incident) → runs every gate
```

The existing skills drift script compares lessons with skills. Assay extends the check to lessons vs. cases: any lesson that has no case gets flagged.

---

## 8. Reusable edges across projects

Each eval plan has a **Reusable blocks** section (§7). When a component has a proven score, such as MANIFEST's 6-provider fallback chain at a measured accuracy, that becomes a SAMO Lab building-block card with its eval evidence. Another project can adopt the block together with its cases.

---

## 9. Privacy

- The public framework repo contains only `privacy: public` cases.
- Client data (SAL crew, insurance docs), trading positions and samocapture contents are always `private`.
- Public demos use synthetic cases that mirror the shape of real ones.

---

## 10. Cost tiers per run

| Tier | Contents | When |
|---|---|---|
| **fast** | L0 + L1 + incident cases | Every commit / session close |
| **standard** | + L2 golden set | Every gate, weekly |
| **full** | + L3 judged + L4 scenarios | Gate G2+ and before any release |
