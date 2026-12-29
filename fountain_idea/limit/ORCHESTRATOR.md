# Orchestrator state (rewritten by the orchestrator after each round; read this first after a compaction)

- Owner's ask (2026-12-28 22:00 EST): work unattended about 8 hours, **stop by 06:00 EST 2026-12-29**; loop on trials to get
  as near the Shannon limit as feasible in typical HF channels, under a peak-envelope-power limit and 500 Hz width;
  all work on branch `shannon-limit` only (commit there, do not push); notes in `limit/TRIALS.md`; dnote read-only;
  do the work in sub-agents (pick the model per task) so the main context grows slowly.
- How the loop runs: sub-agents are spawned with the Agent tool by name; each reads `limit/CONTEXT.md`, writes only under
  `limit/<track>/`, appends to `limit/TRIALS.md`, and reports in under 300 words. Only the orchestrator runs git writes.
  Tell agents NOT to spawn sub-agents of their own (their hand-backs land in the orchestrator's context).
- CPU: 8 cores; keep to four compute tracks at 2 cores each.
- At the end: final integrated measurement on `limit/bench.py` (white noise + fading), a summary section at the bottom of
  `limit/TRIALS.md`, a last commit, and a short report to the owner. Moving results into dnote needs the owner's yes.

## Round 1 (launched 22:05)
| track | model | status | result |
|---|---|---|---|
| bench | opus | running | `limit/bench.py` usable; BASELINE.md pending |
| calc | fable | running | |
| code | opus | running | early: give-up rule costs 4.5% / 2.6% at -15 / -12 dB; 1/9-1/11 code gets 0.86-0.88 of limit vs 0.81-0.84 |
| iterate | fable | running | |
| research-theory | opus | done | `limit/research/theory.md`: 64-valued code with multiplied repeats; numerator 11; 4 phases below -8 dB; phase as a search state (pilots 12.7% -> 5%); irregular repetition fitted to the search's curve |
| research-hf | sonnet | done | `limit/research/hf.md`: typical = two-path Rayleigh, moderate 0.5 Hz / 1 ms, bracket quiet 0.1 / 0.5 and disturbed 1 / 2; fading costs 6-17% of the steady limit |

## Queue for round 2 (launch as cores free)
- pilots: fewer known symbols, phase tracked in the search / decoder-aided fit; judged on the fading channels.
- alphabet: 8 phases early, 4 later in the stream (and whatever `calc` says wins at each strength).
- nonbinary: 64-valued code (two phases per symbol) with multiplied repeats, if `iterate` has not found a better partner.
- integrate: winners combined in one modem under `limit/final/`, measured on the bench.
