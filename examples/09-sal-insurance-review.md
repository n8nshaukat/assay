# SAL Insurance Compliance Review — Eval Plan (reference, non-code)

| Field | Value |
|---|---|
| Build type | Document review vs. contract clauses; output is an audit-ready gap analysis |
| Current phase | Done by hand with Claude, once (a contractor's policy wordings vs. a three-line coverage clause) |
| Eval maturity | **E0**, but the past review is a ready-made labelled case |
| Status source | Memory as of 2026-09 |

**Why include it:** it shows evals apply to *knowledge work*, not just apps. The "product" is a repeatable review procedure, which could later be a skill.

## 1. What "good" means
- Every required coverage type is identified as met / not met / not evidenced, with no false "met"
- Limits and **currency** are checked (GBP vs. EUR/USD was a real gap)
- **Document type** is checked (policy wording ≠ certificate of insurance)
- Output follows your structure: document ID → gap per sub-clause → actions

## 3. Eval inventory (target)

| Prefix | Component | Level | Scorer | Cases | Threshold |
|---|---|---|---|---|---|
| ins-l2 | Coverage type detection | L2 | set_f1 | 10 docs | recall 1.0 |
| ins-l1 | Limit + currency check | L1 | exact | 15 | 100% |
| ins-l1 | Doc-type classification (wording / certificate / schedule) | L1 | exact | 10 | 100% |
| ins-l1 | Output structure present | L1 | contains | all | 100% |
| ins-l3 | Actions are specific and correct | L3 | rubric_judge | 5 | calibrated |

**Recall over precision:** a missed gap is worse than a false alarm, so recall has to be 1.0.

## 6. Path to end state
Turn that past review into case #1 (all three coverages "not met", currency mismatch, wrong doc type). Add synthetic certificates (pass, borderline £4.9M, wrong currency) → package as a `contract-insurance-review` skill once the cases pass (E2). The same pattern fits the FPSO towing checklist (checklist completeness = set_f1).
