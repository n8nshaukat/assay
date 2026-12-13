# Kestrel (options decision support) + alert monitor — Eval Plan (reference)

| Field | Value |
|---|---|
| Build type | Decision support: pre-market dashboard, trade suggestions, alerts, n8n headless pipeline |
| Current phase | MVP; dashboard works, headless n8n deployment pending |
| Eval maturity | **E1** |
| Status source | Memory as of 2026-09/12; verify |

## 1. What "good" means
- **No suggestion ever breaks a standing rule** (no short premium through earnings, spreads only, a per-ticker size cap, sector hedge first, fixed % risk per trade). This is the hard safety layer.
- Data pulled matches IBKR (positions, prices, expiries within 7 days)
- Suggestions are useful: tracked hit rate by label (CAPITALIZE / HEDGE / COUNTER_TRADE / MANAGE / NEW_POSITION)
- Alerts (the monitor) fire when they should and stay quiet otherwise
- The pipeline runs unattended by 8pm SGT on US trading days

## 2. Components and risk

| Component | Risk | Impact | Levels |
|---|---|---|---|
| Rule checker | A suggestion breaks a hard rule | **H** | L1 |
| IBKR data pull | Stale data, auth expired mid-run | H | L0, L1 |
| Earnings calendar | Missed earnings → short premium through earnings | H | L1, L2 |
| Suggestion generator | Plausible but poor trades | M | L3, L5 |
| Alert logic | Missed or false alerts | M | L1 (replay) |
| n8n cron → Telegram | Silent non-run | M | L0, L5 |

## 3. Eval inventory (target)

| Prefix | Component | Level | Scorer | Cases | Threshold |
|---|---|---|---|---|---|
| kestrel-l1 | Rule violations: one case per rule plus edge cases | L1 | exact | 30 | 100% |
| kestrel-l1 | Alert replay on historical price data for one ticker | L1 | set_f1 (alerts vs. expected) | 20 days | ≥ 0.9 |
| kestrel-l2 | Earnings date extraction | L2 | exact | 30 tickers | 100% |
| kestrel-l3 | Suggestion quality vs. your own decision | L3 | rubric_judge | 20 | calibrated |
| kestrel-l5 | Suggestion outcome tracking (5/10-day P&L by label) | L5 | metric | ongoing | trend |
| kestrel-l0 | Daily run happened, report saved | L0 | pass/fail | daily | 100% |

## 4. Gates

| Gate | Meaning here | Status |
|---|---|---|
| G0 | Rules written as testable statements | 🟡 rules written in prose |
| G1 | Dashboard produces suggestions from live data | ✅ |
| G2 | Rule checker at 100%; earnings set passing | ⬜ |
| G3 | n8n headless run with L0 alert if missed | ⬜ |
| G4 | Outcome tracking feeds a monthly label-level review | ⬜ |

## 6. Path to end state
Hard rules as L1 first; it's cheap and catches the most expensive errors (E2). Then headless with a missed-run alert (E3). The 30-day report history already gives the L5 data, so outcome scoring is mostly analysis (E4). **Public version:** framework plus demo dashboard on synthetic positions; the public cases are the rule cases with fake tickers.

## 7. Reusable blocks
- **Rule-checker pattern** (hard constraints as L1 guards in front of AI output) → SAL Command Center destructive actions, Hermes autonomy limits
- **Outcome tracking (L5)** → any recommender

## 8. Next 3 eval actions
1. Write each standing rule as a pass/fail check with 2–3 violating examples.
2. Collect 30 tickers with known earnings dates as the L2 set.
3. Add a "suggestion outcome" column to the existing daily reports.
