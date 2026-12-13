# ModelWatch — Eval Plan (reference) and its role in Assay

| Field | Value |
|---|---|
| Build type | Model discovery, benchmarking and routing; *an eval engine itself* |
| Current phase | Designed (Tier 0–3 funnel, fit-for-use scoring, adversarial grading); migration from Fly.io to Virtualmin/PHP scoped; nothing run operationally |
| Eval maturity | **E0** |
| Status source | Memory as of 2026-08/09; verify |

## Relationship to Assay (decision needed)

| Option | What it means |
|---|---|
| **A. ModelWatch = Assay's model-selection back end** *(recommended)* | Assay owns case format, scorers, gates and project suites. ModelWatch owns the model catalogue, discovery and the generic Tier 0–3 funnel, and runs project selection sets (FRAMEWORK §6) on request. |
| B. Merge into one | One repo, broader scope; risks slowing both |
| C. Keep separate | Duplicate scorers and formats |

## 1. What "good" means (for ModelWatch itself)
- Discovery finds new free models within N days of release
- Tier scores are **reproducible** (same model + same set → score within ±2%)
- Fit-for-use routing picks a model that then passes the consuming project's gate
- Consumers (SAL Ops, MANIFEST) survive the base-URL change in the migration

## 3. Eval inventory (target)

| Prefix | Component | Level | Scorer | Threshold |
|---|---|---|---|---|
| mw-l0 | Endpoints + cron jobs alive post-migration | L0 | pass/fail | 100% |
| mw-l1 | PHP endpoint parity with old FastAPI (same request → same response) | L1 | exact / schema_valid | 100% |
| mw-l2 | Score reproducibility | L2 | numeric_tol | ±2% |
| mw-l4 | Route request → chosen model → passes consumer's selection set | L4 | trace_check | ≥ 90% |

## 6. Path to end state
**The migration is the first eval job.** Record FastAPI responses now as golden parity cases (mw-l1) before the PHP rewrite. Then adopt the Assay case format for its benchmark sets, so a project's selection set runs on ModelWatch unchanged.
