---
samo_card: 1
id: assay
name: Assay
domain: ai-tools
stage: build
visibility: public
portfolio: false
repo: n8nshaukat/assay
account: github-n8nshaukat
hosting: local
provides_blocks: [eval-runner, model-sweep, lessons-drift]
uses_blocks: [model-router]
depends_on: [modelwatch]
blocker: "Phase 3 gate needs real runs on Sumang (diary labels, MANIFEST pages)"
next_action: "On Sumang: label 10-15 diary drafts, run assay calibrate and assay sweep; then wire the 3 pilot suites to real code (Phase 4)"
updated: 2026-12-15
---

# Assay: project state

Evals framework (runner, scorers, judge calibration, cheapest-first model sweep) plus the `evals-setup` Claude skill. Private suites live in each project's own repo; this repo holds only the framework and synthetic examples.

## Done
- Phase 1 Foundation (spec, templates, schema, 9 reference plans, skill)
- Phase 2 Runner + scorers (gate met, see docs/gates/phase-2.md)
- Phase 3 code: rubric judge with calibration gate, model sweep, 6 providers
- Phase 5 piece: `assay lessons` drift check (lessons-learned entries without a regression case)
- v0.4 property cases (optional `[property]` extra): generated inputs, shrinking, fault reports, `evals-setup` mode 6. Piloted on nnp-pricing (2 open findings, see examples/nnp-pricing/FINDINGS.md); Kestrel properties delivered for its private repo

## Next
- Phase 3 gate: real runs on Sumang (see ROADMAP.md "To close Phase 3")
- Phase 4: connect Kestrel, Nibble N Pop and SAL Ops suites to real code
- Phase 5: run `assay lessons` at session close for SAL Ops; results card on SAMO Lab
