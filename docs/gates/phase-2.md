# Gate Review: Assay: Phase 2 (Runner + scorers): 2026-12-13

**Outcome: met.**

## Evidence
| Check | Result |
|---|---|
| Runner unit + integration tests (pytest) | 10/10 pass |
| Demo suite, full tier | 3/3 pass |
| Kestrel rules suite (reference checker) | 24/24 pass |
| Nibble N Pop pricing suite (reference engine) | 18/18 pass |
| SAL Ops incidents on a fixture repo with 4 planted faults | 4/4 faults caught (exit 1); 2 HTTP cases skipped (no env) |
| SAL Ops incidents on the fixed fixture | 4/4 pass (exit 0) |
| Mutation test: 8 planted bugs in the Kestrel/Nibble reference code | 8/8 caught (after adding case kestrel-l1-0024) |

## What the evals caught while being built
| Finding | Fix |
|---|---|
| Kestrel R2 treated a bear put spread (long put above the short strike) as a naked put. Case 0009's expectation was wrong too. | Any long put with the same expiry and qty covers the short; case corrected |
| Mutant "earnings today ≠ through earnings" survived: no case covered it | Added kestrel-l1-0024 |
| Pricing engine crashed (TypeError) when no tier matched instead of returning an error | Returns `no_tier`; never crashes on menu gaps |
| SAL date-write check flagged a correct `Utilities.formatDate(new Date())` (false positive) | Heuristic ignores dates already converted |

## Limits (accepted)
- The pilot suites run against **reference implementations**, not yet the real project code; connecting them is Phase 4.
- `rubric_judge` returns *skipped*; it's Phase 3.
- The SAL date-write check is a text heuristic; treat a hit as "look here", not proof.
