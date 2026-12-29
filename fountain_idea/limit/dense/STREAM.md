# The whole stream's shape plan, for the integrator

Track `calc`, round 3, 2026-12-29 01:00-02:00 EST. Plans run on `limit/final/modem.py:Modem`, imported untouched, through
`limit/dense/stream3.py`. Every number below is from the integrator's receiver (new give-up rule, 16 passes, skipping,
weak-signal loop, parity `g11`), against `8hs2-patient` on the same trials, seed0 2000, bit/s = 1024 / mean airtime.

## The answer

VERDICT

## The rule, and the 16 cells

Rule (the orchestrator's): white noise, `measured`, `moderate`, `disturbed` at -12, -6, 0, +6 dB; maximise the mean percent
gain in bit/s over the 16 cells against `8hs2-patient`; no cell may lose more than 3%.
Percent gain in each cell; 40 trials unless a figure in brackets says fewer; `!` marks a cell with an unread trial.

GRIDTABLE

Plans: `final.modem:final` = today's unfiltered 8 phases until 4.5 s, then 2 phases at 400 symbols/s (the bar).
`aTT` = 4 phases filtered until T.T s, then 2 phases. `bSS_TT` = 8 phases filtered until S.S s, 4 phases filtered until
T.T s, then 2 phases. All parts of the `a` and `b` plans are at 22 samples a symbol.

NOTES

## The plan, exactly (`dense.stream3:b06_45`)

`plan = (("8hs22", 0.6), ("4hs22", 4.5), ("2rc3s", None))`: a part ends on the known run nearest its time.

| part | from - to | shape | samples a symbol | filter | known symbols |
|---|---|---|---|---|---|
| 1 | 0 - 0.6188 s (samples 0 - 4950, 225 symbols) | 8 phases, step 1/8 turn, half sine over 2 symbols: `(8, 22, 11, half_sine, 2)` | 22 (363.6 symbols/s) | yes | opening of 20 (the run 0 3 1 1 1 four times), then runs of 5 (0 3 1 1 1) starting every 30-59 symbols; 20.0% of the part |
| 2 | 0.6188 - 4.4825 s (samples 4950 - 35860, 1405 symbols) | 4 phases, step 1/4 turn, same pulse: `(4, 22, 11, half_sine, 2)` | 22 | yes | opens with a run of 5 (0 3 1 1 1), then runs of 5 starting every 30-50 symbols (mean 41); 12.5% |
| 3 | 4.4825 s - end | 2 phases, raised cosine over 3 symbols: `(2, 22, 11, rc3, 3)` = `2rc3s` | 22 | no | opens with a run of 5 (0 1 1 0 1), then runs of 5 starting every 30-50 symbols; 12.3% |

- **Filter**: `scipy.signal.firwin(45, 0.4 * 8000 / 22, fs=8000)` (Hamming, cut-off 145.45 Hz), symmetric, applied with no
  delay (`np.convolve(x, taps, "same")`). Taps 1 to 23 (24 to 45 mirror 22 to 1): 0.000925, 0.001180, 0.001613, 0.002286,
  0.003254, 0.004563, 0.006246, 0.008319, 0.010781, 0.013611, 0.016772, 0.020204, 0.023833, 0.027571, 0.031317, 0.034966,
  0.038407, 0.041535, 0.044248, 0.046459, 0.048094, 0.049098, 0.049437.
- **Level**: the filtered samples are scaled so that their highest peak over 60000 random symbols of each filtered kind
  equals the constant level of part 3. Parts 1 and 2 therefore run 0.9 dB under part 3 in mean power; the peak is one.
- **Join 1 -> 2** (8 to 4 phases): nothing but the alphabet changes. Phase, pulse, symbol rate and filter run through.
- **Join 2 -> 3** (to 2 phases): the filter ends. Over the 44 samples centred on the join the sent signal goes from the
  filtered samples to the unfiltered ones by a smooth step (`m*m*(3-2m)`), inside the two known runs that meet there.
- First possible try: 1.18 s (today 1.61 s). One receiver rate throughout: 727 Hz (22 samples thinned by 11).

## Peak over mean and width, part by part and at the joins

`join.py b06_45` -> `join_b06_45.log`; `partwidth.py`. Width by density / by total power, 26 dB rule. "Steady" = 300000
random symbols of the shape, at the three spectral resolutions used before (today's 8hs2 reads 485 / 496 / 496 Hz by
density). "In the frames" = the samples as sent, known runs and opening included, 4096-sample windows over 300 messages
(today's 8hs2 reads 495-502 / 385-387 Hz the same way).

| where | peak over mean | by density, steady | by total power, steady | in the frames |
|---|---|---|---|---|
| part 1, 8 phases filtered | 0.91 dB (0.87 steady) | 485 / 496 / 498 Hz | 406 / 398 / 398 Hz | **510 / 404 Hz** |
| part 2, 4 phases filtered | 0.87 dB (0.82 steady) | 485 / 485 / 487 Hz | 391 / 390 / 390 Hz | 491 / 394 Hz |
| part 3, 2 phases | 0.00 dB | 438 / 438 / 438 Hz | 375 / 367 / 367 Hz | 446 / 368 Hz |
| join 1 -> 2, 0.512 s window (0.256 s) | 0.92 dB; peak no higher than elsewhere | | | 509 / 401 Hz (523 / 406) |
| join 2 -> 3, 0.512 s window (0.256 s) | 0.42 dB; peak no higher than elsewhere; envelope never under 0.70 | | | 481 / 383 Hz (477 / 384) |
| whole stream, first 8 s | 0.48 dB | | | |

- Neither join splatters: the turn to 2 phases reads narrower than the part before it, and the 8 -> 4 join reads as part
  1 does on its own in a window that short (508 Hz in 0.256 s).
- **Caution on part 1**: in the frames its first half second reads 510 Hz by density where today's signal reads 495-502
  by the same short-window measure; over a long random run it reads exactly as today's (496). With the filter's cut-off
  at 0.35 instead of 0.40 symbol rates it reads 506 Hz in the frames (ripple 0.96 dB). The 20-symbol opening is in that
  window. Not settled which reading the rule should go by; parts 2 and 3 are inside by either.

## What the integrator must change

1. `stream.KINDS["8hs22"] = (8, 22, 11, half_sine, 2)` (the known run for 8 phases is already there).
2. `FILTER` must cover every leading part of a filtered kind, not only part 1: in `Modem.send` the hand-over belongs at the
   start of the first UNfiltered part (`limit/dense/stream3.py:Plan.send`, 6 lines), and `level` should be taken over
   every filtered kind in the plan (`Plan.__init__`).
3. The plan itself: `plan=(("8hs22", .6), ("4hs22", 4.5), ("2rc3s", None))`.
4. Nothing in the receiver. `Plan` subclasses `Modem` and can be used as it is: `dense.stream3:b06_45`.

CHECKS

## Not settled

OPEN

## Files (all in `limit/dense/`)

`stream3.py` (plans on the integrator's machinery; factories `aTT`, `bSS_TT`), `t3.sh` -> `tune3.jsonl` (tuning, seed0 1000),
`g3.sh` -> `grid3.jsonl`, `g3_a.log`, `g3_b.log` (the 16 cells, seed0 2000), `grid3.py` (the rule's table), `join.py`,
`partwidth.py`, `join_b06_45.log` (peak over mean and widths).

## TL;DR

TLDR
