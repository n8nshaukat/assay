# MANIFEST — Eval Plan (reference)

| Field | Value |
|---|---|
| Build type | Document extraction with a multi-provider AI fallback chain |
| Current phase | MVP, in active use on the MAN B&W S50MC-C manual |
| Eval maturity | **E1** (works on real manuals; no labelled golden set on record) |
| Status source | Memory as of 2026-08; verify |

## 1. What "good" means
- ≥ 95% field accuracy on parts tables; ≥ 99% on constructed Part Numbers (the schema key)
- The fallback chain recovers from any one provider failing, without silent data loss
- Each page costs ≤ a set budget, with free providers used first
- *(Future)* The same engine handles receipts, CVs and certificates for the compare-and-capture idea

## 2. Components and risk

| Component | Risk | Impact | Levels |
|---|---|---|---|
| Page → table extraction | Missed rows, merged cells, continuation rows | H | L2 |
| Part Number construction | Wrong key → duplicate or orphaned parts | H | L1, L2 |
| Fallback chain (Gemini→Groq→OpenRouter→PaddleOCR-VL→Paperless→Tesseract) | Fallback triggers wrongly, or a degraded result is accepted silently | H | L1, L4 |
| Streamlit UI/export | Export drops fields | M | L0, L1 |

## 3. Eval inventory (target)

| Prefix | Component | Level | Scorer | Cases | Threshold |
|---|---|---|---|---|---|
| manifest-l1 | PN construction rules | L1 | exact | 30 | 100% |
| manifest-l2 | Parts tables (clean / scanned / continuation) | L2 | field_accuracy | 50 → 150 | 0.95 |
| manifest-l4 | Provider failure injection | L4 | trace_check | 6 (one per provider) | 100% recovered |
| manifest-l2-cost | Per-page cost/latency | L2 | cost_usd, latency_ms | on all L2 | budget |

## 4. Gates

| Gate | Meaning here | Status |
|---|---|---|
| G0 | Accuracy targets and PN rules written down | 🟡 rules exist in code, no thresholds recorded |
| G1 | Extracts real S50MC-C pages | ✅ |
| G2 | 50 labelled pages scored; PN rules fully unit-tested | ⬜ |
| G3 | Failure injection passes; runs on a second manual type | ⬜ |
| G4 | Every new manual adds sampled pages to the golden set; drift tracked per provider | ⬜ |

## 6. Path to end state
Now (E1) → label 50 S50MC-C pages and fix to threshold (E2) → add a second manual and failure injection (E3) → generalise to the receipts/CV/cert scanner as a new component with its own golden set (E3 for each new doc type).

## 7. Reusable blocks
- **Provider fallback chain** → Ribosome, SAL Ops CV/cert OCR, samocapture ingest. Share it together with its failure-injection cases.
- **field_accuracy scorer with weights** → SAL insurance review, SAL training ingest.

## 8. Next 3 eval actions
1. Label 20 pages (mix of clean, scanned and continuation rows) as the starter golden set.
2. Write PN construction L1 cases from any known PN bugs.
3. Run the 20 pages across providers to get the first model-selection table.
