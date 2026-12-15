---
name: evals-setup
description: Set up or review an Assay eval plan for a project — write evals/EVALS.md, starter cases, and run gate reviews. Use when starting a build phase, closing a phase, or after a bug that should become a regression case.
---

# evals-setup

Applies the Assay framework (levels L0–L5, gates G0–G4, maturity E0–E4) to the current project.

## Modes

**1. Init** (project has no `evals/` folder)
1. Read the project's README, state/lessons files and recent commits.
2. Classify the build type; list components and rate risk H/M/L.
3. Create `evals/EVALS.md` from the Assay template. Fill §1–4 and §9. Mark each gate's status from evidence only, never from assumptions.
4. Propose 10–20 starter cases in `evals/cases/`, incident-sourced first. Set `privacy: private` on anything with real client, trading or personal data.
5. State the eval maturity (E0–E4) in one line, plus the next 3 eval actions.

**2. Gate review** (user says "close phase", "gate review", "are we ready to ship")
1. Use `gate-review.md`. Require a dated run result for each claim.
2. List misses with a decision: fix, accept with reason, or lower threshold with reason.
3. Update EVALS.md §4 and maturity only if the gate is met.

**3. Incident → case** (after any bug fix or new lesson)
1. Write one case reproducing the bug (`source: incident`).
2. Add it to the fast tier.
3. If a lessons-learned file exists, add `lessons: [LL-xxx]` to each incident case and run `assay lessons <suite> --lessons <file>`; it fails on any lesson with no case (untestable ones go in an allow file with a reason).

**4. Model selection** (new AI component, or new candidate model)
1. Build or reuse a 20–50 case selection set.
2. Sweep cheapest-first: local → free (ModelWatch) → Haiku → Sonnet → Opus.
3. Run `assay sweep evals --models models.yaml`; copy the chosen row from `results/model-selection.md` into EVALS.md §5.

**5. Judge calibration** (any L3 rubric case)
1. Have the user label 10–15 cases `label: pass|fail`.
2. Run `assay calibrate evals`; show the disagreements; refine the rubric wording, not the labels, until agreement ≥ min_agreement.

**6. Property catalogue** (deterministic core: pricing, rules engine, geometry, schema; or user says "property tests", "edge cases", "what are we missing")
1. Walk the component and list its invariants in plain words: what must hold for every input (never negative, sums match, more never cheaper, refusals are clean, a riskier trade never clears a violation). Mark each one that rests on an unconfirmed reading as ASSUMPTION.
2. Write each as a function in `<module>_props.py` beside the suite, independent of the implementation (restate the rule; don't import it).
3. Write a `property` case with a `generate:` spec aimed at the edges (tier boundaries, cut-off dates, matching expiries/strikes), `seed` fixed, threshold 1.0.
4. Mutation-check the properties: break the code in a few small ways; every mutant must be caught. If one isn't, tighten the generator or add the missing direction of the rule.
5. Run it. For each fault report, present the smallest failing input and ask the user to decide: fix the code, change the rule, or narrow the generator. Do not fix code on your own in this mode. A confirmed bug also becomes an ordinary incident case (mode 3).

## Rules
- Write evals before code for any new phase: G0 comes first.
- Use the lowest level that can catch the failure. An L3 judge must be a different model and calibrated (≥ 80% agreement with the user's labels).
- Never put private data in a `privacy: public` case.
- Cases are append-only; retire with a reason.
- State the recommended model for the current phase in one line.
- Keep outputs concise; deliver complete files, not snippets to paste.
