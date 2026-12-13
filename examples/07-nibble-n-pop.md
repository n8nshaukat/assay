# Nibble N Pop website — Eval Plan (reference)

| Field | Value |
|---|---|
| Build type | E-commerce + payments + POS: Next.js, Stripe (cards + PayNow), Supabase, Vercel, PWA POS |
| Current phase | Define / early build |
| Eval maturity | **E0**, the ideal point to start G0-first |
| Status source | Memory as of 2026-08/11; verify |
| Covers gap | Public multi-user app with payments |

## 1. What "good" means
- Every price is right across the three patterns: fixed, tiered by pax, fixed-price bundles
- Checkout → payment → order record is consistent (no paid-but-missing or unpaid-but-confirmed orders)
- Seasonal cut-offs are enforced, with delivery up to ~a week before the festive day
- AI customer replies are **drafts only** (your sister approves)
- Running cost ≤ current spend
- The POS works offline at market events and syncs later without duplicates

## 2. Components and risk

| Component | Risk | Impact | Levels |
|---|---|---|---|
| Pricing engine | Wrong price/total | H | L1 |
| Stripe webhook → order | Missed or duplicate order | H | L1, L4 |
| Cut-off / delivery rules | Order accepted past cut-off | M | L1 |
| PWA POS offline sync | Lost or duplicated sale | H | L4 |
| AI reply drafts | Wrong info, or auto-sent | M | L1, L3 |

## 3. Eval inventory (target)

| Prefix | Component | Level | Scorer | Cases | Threshold |
|---|---|---|---|---|---|
| nnp-l1 | Pricing: every menu item × pattern × pax boundary | L1 | numeric_tol (0) | ~60 | 100% |
| nnp-l1 | Cut-off/date rules | L1 | exact | 15 | 100% |
| nnp-l4 | Checkout with Stripe test mode (card, PayNow, failure, refund) | L4 | trace_check | 8 | 100% |
| nnp-l4 | POS offline → reconnect → sync | L4 | trace_check | 5 | 0 lost / 0 dup |
| nnp-l1 | AI reply never auto-sends | L1 | exact | 5 | 100% |
| nnp-l3 | Reply accuracy + tone vs. her edits | L3 | rubric_judge | 15 | calibrated |

## 4. Gates
All ⬜. **G0 now:** generate nnp-l1 pricing cases straight from the existing menu content reference, before the pricing code exists. The phased build doc maps onto G1–G3 directly.

## 7. Reusable blocks
- **Webhook → record consistency cases** → any payment flow (Wayfarer paid features later)
- Draft-reply edit-diff loop (shared with the diary)
