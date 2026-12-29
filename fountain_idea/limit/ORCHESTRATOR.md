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

## Updates
- 22:43 bench done: `limit/BASELINE.md`; 8hs2 delivers 34-50% of Shannon in white noise, 31-42% of ergodic on fading; trial = 1-6 s compute.
- 22:30 iterate (mid-course): with the path KNOWN today's code loops past the one-pass limit (0.330/0.580/0.966 b/sym at -15/-12/-9);
  real receiver at -12 dB 9.04 s -> 7.73 s with the path fitted from true symbols; the loop poisons itself (non-extrinsic beliefs
  refit path and noise). iterate is fixing the loop in `limit/iterate/`. A new code is only a +7% lever.
- 22:50 calc done: `limit/calc/RESULTS.md`. Weak end: 2 phases at 400 sym/s (`limit/calc/two.py:two_rc`) +12-20% at -12 dB on the
  bench, -8% at -6 dB. Strong end: filtered 8 phases +16% at 0 dB (search 64x), 16 phases +3/+11/+24% at +3/+6/+9, linear rings
  above +3 dB (new modem). As-a-whole shape headroom at the weak end is only +4-8%.
- 22:45 launched `budget` (opus): loss ladder on fading channels, deadline 23:55.
- 22:52 launched `splice` (opus): 8 phases then 2 phases in one stream, deadline 00:30.
- Still running from round 1: `code` (deadline 23:55), `iterate` (deadline 00:20).
- Next when cores free: merge (iterate's loop fix + code's low-rate code and give-up rule + splice) into `limit/final/`;
  known-symbol density sweep on fading once the loop fix lands; strong end (16 phases / filtered 8) if time.
- 23:45 iterate round 1 done: `iterate.fixed:auto25` (loop repaired: path refit excludes a symbol's own evidence, weak signal only):
  white -15 dB 14.80 s vs 17.84 built / 15.84 patient; -12 dB 8.14 vs 8.65 / 8.53; fading -12 dB measured 10.40 vs 11.47,
  disturbed 11.34 vs 13.84; unchanged from -9 dB up; 3-5x compute. Codes are a +7% lever at most. Round 2 sent 23:46
  (path knowledge on fading, thinner known runs, `iterate.fixed:best` + CHANGES.md), deadline 01:15.
- 23:48 code round 1 done: `codemodems:nimble` (new give-up rule + skip hopeless tries; -9.8% at -15 dB, -12.5% disturbed -12 dB,
  compute about as today) and `:joined` (+ weak loop + rate-1/11 parity: -16.6% / -6.6% at -15 / -12, +2.1% loss at -9).
  Real parity below 1/5 is worth only 2.4% at -15 dB. Round 2 sent 23:52: code is now the INTEGRATOR, owns `limit/final/`
  (modem.py with a switch per change, README.md, GRID.md), deadline 02:00.
- 23:49 budget done (`limit/budget/`): ladder at -12 / -6 / 0 dB, measured paths: Shannon 220/555/1102, signal with ideal code
  173/359/550, known symbols paid 153/303/467, receiver with true path 113/256/412, give-up off 92/233/385, shipped 90/231/384.
  At -6 and 0 dB the alphabet is the largest loss on every channel; at -12 dB alphabet, code/loop and path fit are each about a fifth.
- 23:55 calc round 2 sent: the dense opening for strong listeners (`limit/dense/`), deadline 01:30.
- Running at 23:55: iterate (r2), splice (deadline 00:30), code (integrator), calc (dense).
- Remaining plan: about 02:00 read `limit/final/GRID.md`; one more improvement round 02:00-04:30 aimed by the grid; final grid
  and write-up 04:30-05:45; stop by 06:00.
