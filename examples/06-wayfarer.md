# Wayfarer (Route Mapper) — Eval Plan (reference)

| Field | Value |
|---|---|
| Build type | Optimisation/routing web app for low-end phones; free stack (OneMap, openrouteservice), AGPL, public |
| Current phase | Define → early prototype; you use it for next-day deliveries, public release waits on latency |
| Eval maturity | **E0** (latency named as the blocker but not measured) |
| Status source | Memory as of 2026-11/12; verify |

## 1. What "good" means
- Route total time/distance within X% of a reference solver on the same stops
- **Plan ready in ≤ N seconds on a base-model phone** (the stated release blocker)
- SG addresses and postcodes geocode correctly (OneMap)
- Hands off cleanly to the user's chosen navigation app
- EN/中文/BM UI usable; Tamil later
- Zero running cost (all free-tier limits respected)

## 2. Components and risk

| Component | Risk | Impact | Levels |
|---|---|---|---|
| Address ingest/geocode | Wrong pin → wrong route | H | L2 |
| Optimiser | Poor ordering | H | L2 (vs. reference) |
| Performance on low-end phone | Lag (current blocker) | **H** | L2 latency, L5 |
| Nav handoff | Deep link breaks | M | L0 |
| Free-tier quotas | Service stops | M | L5 |

## 3. Eval inventory (target)

| Prefix | Component | Level | Scorer | Cases | Threshold |
|---|---|---|---|---|---|
| wayfarer-l2 | Geocode SG addresses / postcodes | L2 | numeric_tol (metres) | 100 | ≤ 50 m, 98% |
| wayfarer-l2 | Route quality vs. reference solver | L2 | numeric_tol (% over best) | 20 stop-sets (5–30 stops) | ≤ 5% |
| wayfarer-l2 | Time to plan, S22 + vivo V60 Lite | L2 | latency_ms | same 20 | ≤ target |
| wayfarer-l0 | Nav handoff links (Google Maps, Waze) | L0 | pass/fail | 4 | 100% |
| wayfarer-l4 | Ingest list → plan → save for tomorrow → navigate | L4 | trace_check | 5 | 100% |

## 4. Gates

| Gate | Meaning here | Status |
|---|---|---|
| G0 | Latency and quality targets set as numbers | ⬜ ← **do this first** |
| G1 | Your own daily routes work | 🟡 works with lag |
| G2 | Geocode + route quality + latency within targets on both test phones | ⬜ |
| G3 | Public release: L4 flows + quota monitoring | ⬜ |
| G4 | User feedback → new stop-set cases | ⬜ |

## 6. Path to end state
Latency is the release blocker, so G0 here means **putting a number on "no lag"** and recording a baseline on both phones. Then optimise against that score instead of by feel. Your saved real delivery routes are the golden stop-sets (anonymise addresses to postcode level before any public case).

## Benchmark
The route-quality reference can be a classic TSP/VRP solver run offline (e.g. OR-Tools) on the same stop-sets. Confirm in ROADMAP Phase 3.
