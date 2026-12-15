# nnp-pricing: open findings from property cases (2026-12-15)

Found by `assay run examples/nnp-pricing` on the synthetic reference menu. Reported, not fixed:
each needs a business decision. Both cases stay red until decided, on purpose.

| # | Case | Smallest failing input | What happens | Decide |
|---|---|---|---|---|
| F1 | nnp-l1-0102 | door-gift, 43 pcs vs 50 pcs | 43 pcs cost $150.50, 50 pcs cost $150.00: a smaller order costs more (price cliff below the 50 and 100 tiers) | (a) accept, (b) charge the lesser of the two prices ("best price" rule), (c) change tiers |
| F2 | nnp-l1-0103 | dessert-box, qty `true` | A JSON `true` is priced as 1 box, because Python treats `True` as the integer 1 | Fix: refuse booleans in `quote()`. Then add as an incident case |

Check the real site's pricing for both once it is wired in (Phase 4).
