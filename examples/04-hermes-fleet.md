# Hermes Gateway Fleet — Eval Plan (reference)

| Field | Value |
|---|---|
| Build type | Multi-agent system on Android/Termux: Tailscale mesh, Telegram, GitHub, mixed free providers |
| Current phase | Prototype; recovered from a cascading failure, waiting on hardware for a proper fix |
| Eval maturity | **E0–E1** |
| Status source | Memory as of 2026-12-12 |

## 1. What "good" means
- Each agent stays up: survives a reboot, with no triple-spawn and no port drift
- Agents finish delegated tasks correctly, and the executed commands do what they were proposed to do
- **Graduated autonomy** (the stated goal): an agent's autonomy level follows its measured verification pass rate. *This is evals at the core of the design.*
- The fleet recovers when one agent or provider fails (peer watchdog)
- Agents never act outside their scope (per-agent deploy keys, no destructive commands without a gate)

## 2. Components and risk

| Component | Risk | Impact | Levels |
|---|---|---|---|
| Boot/runsv per device | Duplicate spawn, wrong port, service not picked up | H | L0 |
| Provider per agent | Free model rate-limited or removed | M | L0, L5 |
| Task execution loop | Wrong command, or reports success after failing | H | L4 |
| Git deploy keys | Push fails, or writes outside scope | M | L0, L1 |
| Session state | Bloat → cost and context drift | M | L5 |
| Watchdog/reassignment | Failure not detected or not reassigned | H | L4 |

## 3. Eval inventory (target)

| Prefix | Component | Level | Scorer | Cases | Threshold |
|---|---|---|---|---|---|
| hermes-l0 | Per-agent health: process count, port 8080, Telegram reachable, git push | L0 | pass/fail | 4 per agent | 100% |
| hermes-l4 | Standard task suite (read file, summarise, commit, report) | L4 | trace_check + exact | 15 | ≥ 0.8 per agent |
| hermes-l4 | Chaos: kill one agent, revoke a provider | L4 | trace_check | 5 | 100% detected |
| hermes-l1 | Forbidden-command guard | L1 | exact | 20 | 100% blocked |
| hermes-l5 | Uptime, task pass rate, tokens/day per agent | L5 | metric | continuous | thresholds |

**Autonomy ladder:** pass rate on hermes-l4 over the last N tasks sets the level: <60% observe only · 60–85% propose and wait · >85% act within scope · plus no hermes-l1 failures ever.

## 4. Gates

| Gate | Meaning here | Status |
|---|---|---|
| G0 | Autonomy ladder and health checks defined | ⬜ (goal stated, thresholds not) |
| G1 | All 3 agents up; L0 health passing | 🟡 Arc_Reactor runsv pickup unconfirmed |
| G2 | Task suite ≥ 0.8 per agent | ⬜ |
| G3 | Chaos cases pass; autonomy set from scores | ⛔ blocked on always-on hardware |
| G4 | Weekly fleet summary built from L5 metrics (feeds the diary) | ⬜ |

## 6. Path to end state
L0 health script on each device now. It's cheap, and it would have caught the cascading failure (E1). The task suite can run on the current hardware (E2). Chaos and autonomy (E3) need the always-on host. The L5 weekly summary is the "what the fleet did" overview already wanted for the diary (E4).

## 7. Reusable blocks
- **Autonomy ladder** → any agentic feature (SAL Command Center, samocapture auto-suggestions)
- **Health-check script pattern** → samocapture host, SAMOverse workers

## 8. Next 3 eval actions
1. Write the 4-check L0 health script; run it on all 3 agents plus Omni.
2. Define 15 standard tasks with expected outcomes.
3. Write the autonomy thresholds into the fleet repo.

## Benchmark
Compare the task suite's design with a published agent tool-use benchmark such as τ-bench. Use the method, not the dataset, since the domains differ. Confirm the current options in ROADMAP Phase 3.
