# Assay: evals framework for persistent builds

Assay defines how a project proves it works at each build phase (levels L0–L5, gates G0–G4), and runs the checks.
It's a SAMO Lab building block: a component with proven eval scores in one project can be carried into another along with its cases.

**Practice vs. project.** Evals are a practice you use inside each build. This repo holds the reusable parts:

| Lives here (Assay, public, MIT) | Lives in each project repo (often private) |
|---|---|
| Framework spec, levels, gates | `evals/EVALS.md`, the project's eval plan |
| Case format + JSON schema | `evals/suite.yaml` + `evals/cases/*.yaml` |
| Runner + scorer library | Project-specific checks and reference code |
| `evals-setup` Claude skill | `evals/results/`, run history (gate evidence) |
| Reference eval plans (`examples/`) | — |

ModelWatch is the model-selection back end: Assay owns the cases and gates, and ModelWatch runs the model sweeps (FRAMEWORK §6).

## Install

```bash
pip install -e .            # from this repo; gives the `assay` command
pip install -e ".[property]"   # optional: property cases (adds Hypothesis)
```

Python ≥ 3.10. Depends on `pyyaml` and `jsonschema`.

## Use

```bash
assay validate path/to/evals                 # schema-check every case
assay validate path/to/evals --public-only   # fail if any case is privacy: private
assay run path/to/evals                      # fast tier: L0 + L1 + all incident cases
assay run path/to/evals --tier standard      # + L2 golden sets
assay run path/to/evals --tier full          # everything
assay run path/to/evals --case kestrel-l1-0013
assay calibrate path/to/evals                # judge vs. your labels; must reach min_agreement
assay sweep path/to/evals --models models.yaml   # cheapest-first model selection
assay lessons path/to/evals --lessons docs/LESSONS_LEARNED.md [--allow allow.txt]   # lessons with no case
```

### Judged evals (L3)
Add `judge: {provider, model}` to suite.yaml and `scorer: {type: rubric_judge, rubric: rubric.yaml}` to cases.
Label 10–15 cases yourself (`label: pass|fail`) and run `assay calibrate`. **Judge scores are skipped until the judge agrees with you** at the rubric's `min_agreement`, and a judge may never grade the model it is judging.

### Property cases (optional)
An ordinary case checks one input you picked. A property case states a rule that must hold for **every** input, generates hundreds of inputs, and shrinks any failure to the smallest input that still breaks the rule. It finds the edge cases nobody thought to write down.

```yaml
- id: nnp-l1-0102
  component: properties
  level: L1
  input:
    generate:                          # what to generate (strategy spec)
      item: {sampled_from: [mini-tart, door-gift, dessert-box]}
      qty: {integers: [1, 130]}
      extra: {integers: [1, 20]}
  expected: [fewer_never_costs_more]   # property functions to check
  scorer: {type: property, module: pricing_props, examples: 300, seed: 1}
  threshold: 1.0
  source: synthetic
  privacy: public
```

```python
# pricing_props.py, next to suite.yaml
def fewer_never_costs_more(inp, out, call):          # take `call` to run the target again
    bigger = call({"item": inp["item"], "qty": inp["qty"] + inp["extra"]})
    return bigger["total"] >= out["total"] or "price cliff"   # True/None = holds; False/str = broken
```

- **Generators:** `integers: [lo, hi]`, `floats: [lo, hi]`, `sampled_from: [..]`, `booleans: true`, `just: v`, `text: {min, max}`, `dates: [lo, hi]`, `lists: {of, min, max, unique}`, `one_of: [..]`, `optional: spec`, `dict: {..}`, `python: module:fn` (your own Hypothesis strategy). A plain mapping is a dict of fields; a plain value is a constant.
- **`no_crash`** is always checked: the target raising an exception for any generated input is a failure.
- **Score** = properties held / properties checked. Same `seed` gives the same result.
- **Fault reports:** each broken property writes `results/faults/<case>--<property>.md` with the smallest failing input and a decide-checklist (fix code / fix rule / narrow generator). Reports, not fixes: a person decides.
- **Aim the generator at the edges.** Random inputs rarely land on a tier boundary or an exact date by chance. Generate near the places where the rules change (tiers, cut-offs, strike ladders), and include past, today and boundary dates.

### Model selection
`target: {type: llm, prompt: "...{field}..."}` sends a prompt template to whichever model the sweep is trying. Python and shell targets can read `ASSAY_PROVIDER` / `ASSAY_MODEL` instead.
`assay sweep` runs the suite per model from `templates/models.yaml` (cheapest first), stops at the first that meets `selection: {min_pass_rate, max_cost_usd}`, and writes `results/model-selection.md`.
Providers: anthropic, openrouter, groq, nvidia, google, ollama (local), mock (offline tests). Keys come from env vars.

Each run writes `results/<run_id>.jsonl` (one record per case), `results/<run_id>.md`, and `results/latest.md`.
Exit code `0` = all pass (skips allowed) · `1` = a fail or error · `2` = invalid suite or privacy breach. This makes it ready for CI and pre-deploy hooks.

### A suite

```
evals/
├── suite.yaml        # name, project, default target
├── cases/*.yaml      # one case per file, or a `cases:` list
└── ...               # reference code / check scripts
```

```yaml
# suite.yaml
name: kestrel-rules
target: {type: python, path: ., callable: kestrel_rules:evaluate}
```

**Targets:** how a case reaches the system under test. A case can override the suite's target.

| Type | Call | Output |
|---|---|---|
| `python` | `module:function(input)` | return value |
| `shell` | `cmd` in `workdir`, input JSON on stdin | stdout (JSON if parseable) |
| `http` | `url`, `method`, `body` | JSON response |
| `static` | none; `input.output` is the recorded output | for replays and judged cases |
| `llm` | prompt template → model (set by the sweep or the target) | model text, or JSON with `parse: json` |

`${VAR}` anywhere in input/target is read from the environment. If it's unset, the case is **skipped**, not failed, so secrets and live URLs never go in case files.
A target can return `_meta: {model, provider, cost_usd}` to record which model answered.

**Scorers:** `exact` (opt. `unordered`), `numeric_tol` (`abs`/`pct`), `set_f1` (`metric: f1|precision|recall`), `field_accuracy` (`weights`, per-field `tolerance`), `regex`, `contains`, `schema_valid` (handy for "at least N items": `{type: array, minItems: N}`), `trace_check`, `latency_ms`, `cost_usd`, `rubric_judge`, `property` (see above). Any scorer takes `field: a.b.c` to score part of the output.

Try it offline: `assay run examples/demo-suite --tier full` · `assay run examples/nnp-pricing` (property cases find 2 open issues on purpose; see its FINDINGS.md) · `assay sweep examples/demo-sweep --models examples/demo-sweep/models.yaml` · `assay calibrate examples/demo-judge` (an always-pass judge, so it fails calibration on purpose)

## Layout

```
FRAMEWORK.md   spec          ROADMAP.md   phases and gate status     COVERAGE.md   build types and gaps
templates/     EVALS.md, eval-case.yaml, rubric.yaml, gate-review.md
schema/        eval-case.schema.json (copy shipped in src/assay/schema.json)
src/assay/     runner: cli, core, targets, scorers, report
tests/         pytest
examples/      9 reference eval plans + demo-suite
skill/         evals-setup Claude skill
docs/gates/    gate review records for Assay itself
```

## Principles

1. Write evals before code: G0 opens every phase.
2. Every bug becomes a case.
3. Prefer deterministic scorers; use a judge only when needed, calibrated.
4. Evals pick the model: the cheapest one that passes.
5. Private data stays in private repos (`--public-only` enforces this).
6. A fast tier exists, so evals actually get run.
