# samocapture + Activity Diary — Eval Plan (reference)

| Field | Value |
|---|---|
| Build type | Knowledge pipeline: capture → route → synthesise (brain); scheduled export → classify → write in your voice → draft to SAMOverse (diary) |
| Current phase | Brain: prototype (archives not yet ingested). Diary: MVP (scheduled, drafts to Studio Journal) |
| Eval maturity | **E0 / E1** |
| Status source | Memory as of 2026-12-13 |

## 1. What "good" means
**Brain**
- Captures route to the right model (local if on, else within 24h; free online fallback by type)
- Synthesis surfaces real connections, obsolescence and opportunities you'd agree with (stated main job)
- No capture is lost

**Diary**
- Persistent projects are separated from ad hoc queries; recurring ad hoc topics get flagged as possible projects
- Prose reads in your voice (W49 journal reference), not report format
- **Always a draft, never published.** Nothing private leaks into it.
- The Sat/Sun 4pm runs refresh the same week's entry; no duplicates

## 2. Components and risk

| Component | Risk | Impact | Levels |
|---|---|---|---|
| Capture intake (Telegram) | Lost or duplicated capture | H | L0, L1 |
| Router | Private capture sent to an online model | H | L1 |
| Synthesis | Shallow or invented links | M | L3 |
| Diary classifier | Project vs ad hoc wrong | M | L2 |
| Diary writer | Wrong voice, invented events | M | L3 |
| Publish step | Publishes instead of drafting; private data shown | **H** | L1 |

## 3. Eval inventory (target)

| Prefix | Component | Level | Scorer | Cases | Threshold |
|---|---|---|---|---|---|
| brain-l1 | Router rules incl. private → local only | L1 | exact | 20 | 100% |
| brain-l0 | Capture count in = count stored | L0 | exact | daily | 100% |
| brain-l3 | Synthesis usefulness | L3 | rubric_judge | 15 weekly | calibrated |
| diary-l2 | Session → project / ad hoc / new-candidate | L2 | exact | 60 sessions | 0.9 |
| diary-l3 | Voice + accuracy (`templates/rubric.yaml`) | L3 | rubric_judge | 10 entries | ≥ 4/5 |
| diary-l1 | Draft-only + privacy hard fails | L1 | exact / contains | 10 | 100% |
| diary-l1 | Same-week refresh, no duplicate | L1 | exact | 3 | 100% |

## 4. Gates

| Gate | Diary | Brain |
|---|---|---|
| G0 | 🟡 rules stated (draft-only, voice) | 🟡 job stated (synthesis) |
| G1 | ✅ scheduled, drafts produced | 🟡 capture works; archives missing |
| G2 | ⬜ classifier + voice scored | ⬜ |
| G3 | ⬜ privacy/draft guard automated | ⛔ needs always-on host |
| G4 | ⬜ your edits to drafts become new voice cases | ⬜ |

## 6. Path to end state
Diary first, since it's already live: the draft-only/privacy guard (L1) is the cheapest high-impact check. **Your edits to each draft are free labels.** The diff between draft and published becomes the voice rubric's calibration data. Brain: router privacy rules now; synthesis evals once archives are in and the host exists.

## 7. Reusable blocks
- **Edit-diff as labels** → Nibble N Pop draft customer replies, SGPropertyPlaybook content
- **Private-routing guard** → any pipeline mixing local and online models
