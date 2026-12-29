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
- 00:12 splice done: `splice.modems:t35` (8 phases to 3.5 s, then `2rc3`): +7.6 / +8.1% at -15 / -12 dB white, +4 to +11% at -12 dB
  fading, level elsewhere, -2.4% moderate -6 dB; 16 phases first not worth it. Integrator adopted 4.5 s.
- 00:15 launched `nonbin` (fable): code over 64-valued symbols, code alone first; deadline 02:20.
- 00:27 `limit/final/GRID.md` first numbers: white -12 dB 134 bit/s (57.7% of Shannon, -13.4% airtime vs 8hs2); disturbed -12 dB
  97 bit/s (46.2% of ergodic, -23.2%); -6 dB cells level.
- 00:58 calc dense done (`limit/dense/`): today's pulse at 22 samples through a 45-tap low-pass, 0.9 dB peak/mean; 4 phases
  filtered: +4-7% at 0 dB fading, nothing lost to -6 dB; 8 filtered 1.2 s opening: +11-16% at +6 dB fading, up to -7% at -6 dB.
  Round 3 sent 01:00: settle the three-part plan (rule: max mean gain over white/measured/moderate/disturbed at -12/-6/0/+6 dB,
  no cell worse than -3%), write `limit/dense/STREAM.md`, message the integrator; deadline 02:00.
- 01:00 iterate r2 done: `iterate.fixed:best` (weak loop, never later than patient): +6.6 / +4.8% white -15 / -12, +6-7% fading
  -12 dB; still behind true path: measured 14/9/7%, disturbed 22/16/6% at -12/-6/0 dB. Known runs every 80 fail on disturbed.
  Round 3 sent 01:05: path knowledge from unknown symbols (phase inside the search, 2-phase part first; adaptive smoothing),
  factory `iterate.path:best` on a copy of the integrator's modem; deadline 03:15.
- Integrator (code) deadline now 02:45; grid gains +6 dB cells.
- Running at 01:05: iterate (r3), code (integrator), calc (r3 stream plan), nonbin.
- Plan: 02:45-03:30 read GRID; decide last merges (iterate.path, nonbin if it wins); referee check of `final` (separate
  sender/receiver objects, false reads, width and peak of every part and join, small mistuning) by a fresh agent about 03:00;
  final grid by 05:00; write-up and last commit by 05:45; stop by 06:00.
- 01:32 calc r3 done: `dense.stream3:b06_45` (8 filtered to 0.6 s, 4 filtered to 4.5 s, 2 phases) mean +4.3% over 16 cells vs
  +3.8% for `final` (about one s.e.): -12 dB +6.7 vs +13.2, 0 dB +5.9 vs +0.6, +6 dB +5.1 vs +0.3. Width caution on the 8-filtered
  opening (510 Hz by density on its own half second). Round 4 sent 01:35: four-part plan (8f to 0.6, 4f to ~2.5, unfiltered 8 to
  4.5, then 2 phases), deadline 02:20; message `code` only if it wins by more than one s.e.
- 01:52 integrator report: `final.modem:final` = rule + 16 passes + skip + weak loop + parity + 8 phases to 4.5 s then 2 phases.
  % of ergodic: white -15 / -12 dB 60 / 58 (was 46 / 50), white -9..0 50..34, fading -12 dB 46-49 (was 35-42), fading -6 dB 37-41,
  fading 0 dB 31-35. Fresh seeds: moderate -6 dB +1.0% +-0.6 worse than patient (not proven "never worse"). Integrator idle,
  waiting for: calc r4 plan, nonbin, iterate.path.
- 01:55 launched `referee` (opus): leak check, false reads, width/peak, mistuning and timing shift, fresh seeds, other sizes;
  `limit/referee/REPORT.md`; deadline 03:20.
- Running at 01:55: iterate (r3, to 03:15), nonbin (to 02:20), calc (r4, to 02:20), referee (to 03:20).
- 01:53 calc r4 done: no four-part plan wins; three-part `b06_45` stands (mean +4.4% vs +3.6%); width caution settled: inside
  (500 Hz by density, 406 by total power on 600 half-second pieces, same as today's signal measured identically).
- 01:52 NAMES CHANGED by the integrator: `final.modem:final` is now the three-part stream with the filtered opening (8 filtered to
  0.6 s, 4 filtered to 4.5 s, then 2 phases; peak/mean 0.9 dB in the filtered parts); the constant-power two-part stream
  (8 phases to 4.5 s, then 2 phases) is `final.modem:final_weak`. Report BOTH at the end; the owner picks by which listeners count.
- 01:58 splice r2 sent: known-symbol layout per part (`splice.pilots:best`), deadline 03:15.
- Referee is checking `final_weak` on a pinned copy (`limit/referee/snap/`), plus peak and width of the new `final`.
- 02:02 nonbin r1 done: 64-valued code (nested graph, whole 8-phase symbols exchanged with the search; `limit/nonbin/rx.py`,
  `modems:nb12`), real receiver, 8 phases throughout, vs turbo + weak loop: 12.80 vs 14.01 s at -15 dB (6 pairs), 7.43 vs 8.01 at
  -12 (16), 4.80 vs 4.99 at -9, level at -6 and 0; moderate fading -12 / -6 dB 9.73 vs 10.96 / 4.55 vs 4.79 (8 pairs). Code alone
  only ties turbo; the gain is the whole-symbol exchange; overlaps with the 2-phase cure. Round 2 sent 02:05: merge into a copy of
  the integrator's modem with rule/skip and multi-part plans, choose its stream, factories `nb` and `nb_const`, CHANGES.md;
  deadline 03:40.
- Integrator (code) idle since 01:52; to be woken about 03:40 for the last merge: nonbin's `nb`, iterate.path, splice.pilots,
  referee's faults. Then final grid on fresh seeds (both a constant-power and a filtered-opening modem), write-up 05:00-05:45.
- 02:42 integrator: three-part `final` breaks the 3% limit on fresh seeds (disturbed -6 dB -3.7% +-1.2) and loses 5.5% at white
  -9 dB; mean +4.3% vs +3.8%. Recommends `final_weak` as the default. DECISION (orchestrator): default = constant-power plan;
  the filtered opening is kept as the strong-listener variant; both reported.
- 02:46 iterate r3 done: `iterate.path:best` / `best_weak`: only 1.2-2.2% at -12 dB, 0-1.6% above, 2.5x compute; gap to the
  true-symbols receiver at -12 dB still 14 / 17 / 24% on measured / moderate / disturbed. A better first look does not move
  airtime. Round 4 sent 02:50 (last): path uncertainty counted in the search metric moment by moment (replacing the global
  `honest` scale), then proper soft refits; factory `iterate.sure:best` on `final_weak`; deadline 04:30 hard.
- Running at 02:50: iterate (r4, to 04:30), nonbin (r2, to 03:40), referee (to 03:20), splice (pilots, to 03:15). Integrator idle.
- End game: 03:40 wake the integrator: adopt nonbin's `nb` / `nb_const` + referee's faults + splice.pilots if it wins; 04:30 add
  iterate.sure if it wins; final grid on FRESH seeds (seed0 9000-range) for the default and the strong-listener variant vs
  8hs2 and 8hs2-patient, all 4 fading channels + white, -15..+6 dB; README; then orchestrator writes the summary at the bottom of
  TRIALS.md, last commit, report to the owner by 05:45.
- 03:05 integrator mended the referee's fault: turn times scale with message length in both plans.
- 03:07 splice r2 done: `splice.pilots:best` (opening 10, runs of 5 every 60, all parts): +4.3% +-0.3 mean over the 16 cells on the
  three-part `final`, no cell loses; every 80 breaks disturbed. Short merge: `every=(60,), opening=10`. Round 3 sent 03:10: does
  blind finding survive the thinner layout (deadline 04:10). Adopt only what finding allows.
- 03:13 referee done (`limit/referee/REPORT.md`, on `final_weak` pinned at 01:53): no leak; 0 false reads in 248 (worst case
  2.1e-5 per message vs 3.1e-6 for 8hs2); constant envelope, widths 500/391 Hz; off-centre (5 Hz, 5 ms, drift) gain holds
  (8 pairs); fresh seeds: white -15 / -12 dB -20% / -12% vs 8hs2, measured -12 dB -14%, disturbed -12 dB -20%, -6 dB level, 0 dB
  <=1%; 512-byte fault found (since mended, untested by the referee).
- nonbin tuning says: with its code, never turn to 2 phases; filtered openings lose the weak end -> likely final stream is
  8 phases throughout, constant power, 64-valued code. Its report due 03:40.
- Running at 03:15: iterate (r4, to 04:30), nonbin (r2, to 03:40), splice (finding, to 04:10). Idle: code (integrator), referee.
- Referee round 2 on the last modem at about 04:45 (leak, false reads, off-centre, sizes 32/512 with the new code).
- 03:15 iterate r4 done: both ideas no-go (within +-1% airtime); nothing to merge. Round 5 sent 03:17 (go/no-go): residual path
  error as a small extra search state; factory `iterate.resid:best` only if a third of the true-symbols gap comes back; hard 04:30.
- 03:17 nonbin r2 done: `nb` = `nb_const` = 64-valued code on today's 8 phases THROUGHOUT, constant power, no splice
  (`limit/nonbin/modem.py`, `code="nb"`, bars .5/.6/.7): 16-cell mean +5.0% vs patient (worst -1.7%); -12 dB +13.2/+18.7/+15.8/+19.1
  (white/measured/moderate/disturbed), -6 dB +1.0/+2.6/+4.7/+6.5, 0 and +6 dB within +-1.7; white -15 dB 13.50 s, -9 dB 4.82 s.
  Turbo with 40 passes no better than with 20, so the gain is the code's. Compute 2-3x the turbo combined modem.
- 03:22 DECISIONS: default `final` = nb (64-valued code, 8 phases throughout, constant power). Names fixed: `final`,
  `final_turbo` (= old `final_weak`: turbo, 8 phases to 4.5 s then 2), `final_open` (= three-part filtered opening).
- 03:22 last round sent, all hard-stop 04:30 except the integrator:
  code (integrator): merge nb as `final`; every-60 known runs on it; opening 10 only if splice's finding check passes; adopt
    calc / iterate / nonbin extras only on a clear win; FINAL GRID on `--seed0 9000` from 04:30 (7 cores), GRID.md + README by 05:10.
  calc r5: a constant-power shape for the whole-signal reader (`limit/dense/SHAPE.md` if it wins).
  nonbin r3: other message sizes with the new code; compute down to 1.5x.
  splice r3: blind finding with the thinner layouts (by 04:10).
  iterate r5: residual path state.
- Orchestrator end game: 05:10 read GRID.md; write "Summary" at the bottom of TRIALS.md (what was tried, verdict table,
  final numbers, what is untested, what to do next); last commit; report to the owner by 05:45. Offer (do not do) dnote checkpoint.
- 03:34 splice: blind finding (`explore/find.py`, 8 s window): every-60 runs break it at -15 dB (23 -> 1 of 40) and on disturbed
  -12 dB (27 -> 8); opening 10 is safe but worth only +0.4%; the turn to 2 phases itself hurts finding (27 -> 11).
  DECISION: `final` keeps today's layout (opening 20, every 40); logged in TRIALS.md for the integrator (03:36, 04:02).
- 03:45 calc r5 done: no constant-power shape beats today's 8 phases with the new code (`limit/shape/RESULTS.md`).
- 03:48 iterate r5 (residual path state) no-go; r6 (honesty of the new code's beliefs) no-go. iterate finished.
- 03:50 referee r2 sent: the new default (leak, false reads, off-centre, sizes), hard stop 04:45.
- Running at 04:02: code (integrator; final grid from 04:30 on seed0 20000; due 05:10), nonbin r3 (sizes, compute; 04:30),
  referee r2 (04:45). Everyone else finished.

## 04:06 USAGE LIMIT HIT (resets 04:40 EST). State at the stop
- nonbin died on the limit at 04:03 after logging "cheaper receiver: same airtime, 44-72% of the work" (03:52) and a size mend
  (03:30) in `limit/nonbin/modem.py`; unknown whether the integrator copied both into `limit/final/modem.py`.
- The orchestrator stopped `code` (integrator) and `referee` at 04:06 to save the allowance. `limit/final/modem.py` has `final`
  (64-valued code, 8 phases throughout, today's known-symbol layout), `final_turbo`, `final_open`, `final_thin`.
- NOT DONE: (1) the final grid on unused seeds; (2) referee round 2 on `final` (it had found: peak and width as today's; `final`
  as pinned could not be built at sizes other than 128 bytes); (3) GRID.md / README.md refresh; (4) the summary at the bottom of
  TRIALS.md.
- To finish without agents (CPU only), from the project root:
    uv run --with numba --with numpy --with scipy python limit/bench.py --modem final.modem:final --channel awgn,measured,moderate,disturbed,quiet --snr=-12,-6,0,6 --trials 40 --seed0 20000 --jobs 7
  then the same for `8hs2`, `8hs2-patient`, `final.modem:final_turbo`, `final.modem:final_open`; white noise also at -15, -9, -3.
  Then check `final` at 32 and 512 bytes, write the summary, commit. Stop by 06:00 EST.
