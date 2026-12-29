# The whole stream's shape plan, for the integrator

Track `calc`, round 3, 2026-12-29 01:00-02:00 EST. Plans run on `limit/final/modem.py:Modem`, imported untouched, through
`limit/dense/stream3.py`. Every number below is from the integrator's receiver (new give-up rule, 16 passes, skipping,
weak-signal loop, parity `g11`), against `8hs2-patient` on the same trials, seed0 2000, bit/s = 1024 / mean airtime.

## The answer

**By the rule the three-part plan wins, but only just: 8 phases filtered to 0.6 s, 4 phases filtered to 4.5 s, then 2
phases (`dense.stream3:b06_45`). Mean gain over the 16 cells +4.3% against +3.8% for the bar, worst cell -2.9% (limit
-3%). The half point between them is one standard error; what is solid is that the plan moves the gain from the
weakest listeners to everyone at 0 dB and above.**

| plan | mean of 16 | worst cell | -12 dB | -6 dB | 0 dB | +6 dB |
|---|---|---|---|---|---|---|
| the bar: today's 8 phases to 4.5 s, then 2 phases (`final.modem:final`) | +3.8% (s.e. 0.3) | 0.0% | +13.2% | +1.3% | +0.6% | +0.3% |
| **8 filtered to 0.6 s, 4 filtered to 4.5 s, then 2 phases (`dense.stream3:b06_45`)** | **+4.3%** (s.e. 0.4) | -2.9% | +6.7% | -0.6% | +5.9% | +5.1% |
| 4 filtered to 4.5 s, then 2 phases (`dense.stream3:a45`, 24 trials a cell) | +3.6% (s.e. 0.4) | **-7.5%** | +8.6% | +1.7% | +5.8% | -1.8% |

(Columns -12 to +6 dB: mean over the four channels.)

- **Both streams run** on the integrator's machinery: the three-part one and the two-part one (`a45`). The turn to 2
  phases is settled: 2 phases at 22 samples a symbol so that one receiver rate serves the whole stream, the filter
  handed over to unfiltered samples within two known symbols. Keeping the filter on through the 2 phases is 7% worse.
- **4 phases from the start is out by the 3% limit** (-7.5% at +6 dB in white noise); 0.6 s of 8 phases in front mends
  that (+3 to +10% at +6 dB). 0.9 s gains more at +6 dB (+9 to +10%) and breaks the limit at -6 dB on fading (-4% and -7%).
- **The price is at -12 dB**: +6.7% where the bar has +13.2%. It is the body, not the join: a second of 4 phases
  filtered is worth about a tenth less to a -12 dB listener than a second of today's 8 phases.
- **The width caution on part 1 is settled: inside.** By the project's own measure on 600 half-second pieces it reads
  500 Hz by density and 406 Hz by total power, the same as today's signal piece for piece (round 4, below).
- **Round 4 (four-part streams) changed nothing**: see the note at the end. The plan above stands.

## The rule, and the 16 cells

Rule (the orchestrator's): white noise, `measured`, `moderate`, `disturbed` at -12, -6, 0, +6 dB; maximise the mean percent
gain in bit/s over the 16 cells against `8hs2-patient`; no cell may lose more than 3%.
Percent gain in each cell; 40 trials unless a figure in brackets says fewer; `!` marks a cell with an unread trial.

| plan | cells | mean gain | worst cell | white -12 | white -6 | white 0 | white +6 | measured -12 | measured -6 | measured 0 | measured +6 | moderate -12 | moderate -6 | moderate 0 | moderate +6 | disturbed -12 | disturbed -6 | disturbed 0 | disturbed +6 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `dense.stream3:a45` | 16 | +3.6% | -7.5% | +4.2 (24) | +3.1 (24) | +7.3 (24) | -7.5 (24) | +10.3 (24) | +0.3 (24) | +5.9 (24) | +2.4 (24) | +8.2 (24) | +0.1 (24) | +5.0 (24) | -2.6 (24) | +11.7 (24) | +3.3 (24) | +5.1 (24) | +0.7 (24) |
| `dense.stream3:b06_45` | 16 | +4.3% | -2.9% | +4.6 (24) | +0.0 | +8.1 | +3.1 | +7.9 (24) | +0.4 | +7.6 | +9.7 | +5.8 (24) | -2.9 | +4.2 | +3.3 | +8.5 (24) | -0.2 | +3.7 | +4.4 |
| `dense.stream3:b09_45` | 4 | +2.1% | -6.6% |  |  |  | +10.4 (24) |  |  |  |  |  | -4.1 (24) |  | +8.8 (24) |  | -6.6 (24) |  |  |
| `final.modem:final` | 16 | +3.8% | -0.0% | +12.4 | +1.7 | +0.5 | +0.1 | +16.9 | +1.6 | +0.3 | -0.0 | +10.5 | +0.0 | +0.4 | +0.7 | +13.2 | +1.7 | +1.0 | +0.5 |
| `final.modem:four35` | 12 | +5.2% | -3.2% | +6.6 | +2.7 | +7.5 |  | +12.6 | +0.9 | +7.3 |  | +6.5 | -3.2 | +4.7 |  | +11.8 | -0.1 | +5.5 |  |

Paired standard error of each cell, in points (same order of cells):

| plan |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `final.modem:final` | 1.1 | 0.4 | 0.3 | 0.1 | 2.9 | 1.0 | 0.4 | 0.0 | 1.8 | 1.0 | 0.2 | 0.3 | 1.5 | 0.7 | 0.4 | 0.3 |
| `dense.stream3:b06_45` | 1.3 | 0.8 | 0.8 | 0.7 | 2.0 | 1.3 | 2.1 | 3.0 | 2.3 | 1.2 | 0.9 | 1.1 | 1.9 | 1.9 | 1.3 | 1.1 |
| `dense.stream3:a45` | 1.9 | 1.1 | 1.4 | 0.4 | 1.8 | 1.5 | 1.7 | 3.3 | 2.4 | 1.3 | 1.6 | 1.2 | 2.5 | 1.8 | 1.1 | 1.6 |

Plans: `final.modem:final` = today's unfiltered 8 phases until 4.5 s, then 2 phases at 400 symbols/s (the bar).
`aTT` = 4 phases filtered until T.T s, then 2 phases. `bSS_TT` = 8 phases filtered until S.S s, 4 phases filtered until
T.T s, then 2 phases. All parts of the `a` and `b` plans are at 22 samples a symbol.

- `a45` and `final.modem:four35` (the integrator's own run of the 4-phase body, turn at 3.5 s) break the 3% limit: 4
  phases cannot serve a +6 dB listener in white noise (-7.5%), and with the turn at 3.5 s `moderate` at -6 dB loses 3.2%.
- The 0.6 s of 8 phases in front is what mends +6 dB. A longer opening gains more there and breaks the limit at -6 dB on
  fading: round 2's real stream with 1.2 s lost 7% on `moderate` and `disturbed` at -6 dB; `b09_45` (0.9 s, 24 trials) lost 4.1% and 6.6% on `moderate` and
  `disturbed` at -6 dB, for +10.4% and +8.8% at +6 dB on white noise and `moderate`.
- Tuning was on seed0 1000 with 16 trials a cell, too few to place the two times to better than a few points; 0.6 s and
  4.5 s were chosen for the limit, not for the mean.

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
- **Part 1, settled in round 4** (`opening.py`, 600 messages, the opening as sent, 0 - 0.619 s, against the same piece of
  today's 8hs2): by the project's own measure (`explore/compare.py:shape`'s spectrum: Welch, Hann, 1024-sample segments)
  it reads **500 Hz by density and 406 Hz by total power; today's signal reads 500 and 406 Hz** in the same piece (500
  and 391 Hz in later pieces). Inside, exactly as today's signal is. With 4096-sample segments it reads 512 / 402 Hz
  where today's reads 500-504 / 387 Hz (single sixths of today's pieces reach 512-520): 2% wider than today's by a
  measure four times finer than the project's. The 510 Hz of the table above is that finer measure.

## What the integrator must change

1. `stream.KINDS["8hs22"] = (8, 22, 11, half_sine, 2)` (the known run for 8 phases is already there).
2. `FILTER` must cover every leading part of a filtered kind, not only part 1: in `Modem.send` the hand-over belongs at the
   start of the first UNfiltered part (`limit/dense/stream3.py:Plan.send`, 6 lines), and `level` should be taken over
   every filtered kind in the plan (`Plan.__init__`).
3. The plan itself: `plan=(("8hs22", .6), ("4hs22", 4.5), ("2rc3s", None))`.
4. Nothing in the receiver. `Plan` subclasses `Modem` and can be used as it is: `dense.stream3:b06_45`.

Checks: `dense.stream3:a35` (the subclass, plan as `final.modem:four35`) gives `four35`'s airtime on the same 16 tuning
trials (8.18 s, white noise, -12 dB). All trials of every plan above were read, none wrong.

## Not settled

- The two times. 0.9 s for the opening and 4.0 s for the turn were not run on the 16 cells.
- The weak end. At -12 dB a second of 4 phases filtered is worth about a tenth less than a second of today's 8 phases
  in this receiver, which is the whole of the -12 dB shortfall against the bar: the 2 phases at 22 samples are as good
  as at 20 (7.58 against 7.46 s throughout, white noise, -12 dB, 24 trials) and the join costs nothing measurable. A
  body that does not lose there was not found.
- `quiet`, -9 and -3 dB and +3 dB are outside the rule's grid and were not run for the chosen plan.

## Round 4: four-part streams (nothing wins clearly; the plan above stands)

The orchestrator's idea: keep the dense start and give the weak end back its unfiltered, constant-power signal. The
machinery takes one receiver rate for a whole stream, so "today's 8 phases" in the middle goes at 33 samples a symbol
(`8hs33`: 242.4 symbols/s, no filter, constant power, 452 Hz) beside the 22-sample parts. Same receiver, same seeds
(seed0 2000), 24 trials a cell; to compare like with like, the first three rows are all on the first 24 trials.

| plan | mean of 16 | worst cell | -12 dB | -6 dB | 0 dB | +6 dB |
|---|---|---|---|---|---|---|
| the bar, `final.modem:final` | +3.6% | -0.3% | +12.9% | +0.6% | +0.6% | +0.3% |
| the plan above, `b06_45` | **+4.4%** | -3.0% | +6.7% | -0.3% | +6.0% | +5.0% |
| four parts: 8 filtered to 0.6 s, 4 filtered to 2.5 s, 8 unfiltered to 4.5 s, 2 phases (`c06_25_45`) | +4.0% | **-4.4%** | +7.8% | -2.2% | +5.4% | +5.0% |
| the same with the second switch at 3.0 s (`c06_30_45`), the -6 dB cells only | | **-6.1%** | | -3.2% | | |
| four parts with unfiltered 4 phases in the middle (`f06_25_45`: `4hs33`), -12 dB and three -6 dB cells | | **-5.9%** | +8.5% | -3.1% (three cells) | | |
| no 8-phase opening: 4 filtered to 2.5 s, 8 unfiltered to 4.5 s, 2 phases (`d25_45`), white noise +6 dB only | | **-7.5%** | | | | |

- **Nothing wins clearly.** The four-part stream gives the -12 dB listeners back 1 point of the 6 they lost and takes
  2 from the -6 dB listeners and half a point at 0 dB: mean +4.0% against +4.4%, and `moderate` at -6 dB falls to -4.4%,
  past the limit. A later second switch and unfiltered 4 phases in the middle are no better at -6 dB.
- Why so little comes back: a weak listener loses a tenth per second only during the 4-phase body, and shortening
  that body from 3.9 s to 1.9 s returns 0.1-0.2 s of its 8 s; the rest of the bar's lead at -12 dB is the first 2 s, which
  the 0 dB listeners need dense. And the slower unfiltered 8 phases serve -6 dB listeners worse than the filtered 4.
- Without the 8-phase opening the stream breaks the limit at +6 dB in white noise whatever follows (4 phases cannot be
  read before 1.77 s): the opening is worth 10 points there and costs about 2 points at -6 dB.
- The plan above (`b06_45`) stands.

## Files (all in `limit/dense/`)

`stream3.py` (plans on the integrator's machinery; factories `aTT`, `bSS_TT`), `t3.sh` -> `tune3.jsonl` (tuning, seed0 1000),
`g3.sh` -> `grid3.jsonl`, `g3_a.log`, `g3_b.log` (the 16 cells, seed0 2000), `grid3.py` (the rule's table), `join.py`,
`partwidth.py`, `join_b06_45.log` (peak over mean and widths); `opening.py` (part 1's width by the project's measure); `g4_*.log` (round 4).

## TL;DR

- By the rule: `dense.stream3:b06_45` = 8 phases filtered to 0.6 s, 4 phases filtered to 4.5 s, 2 phases after. Mean
  +4.3% over the 16 cells against the bar's +3.8%, worst cell -2.9%. The margin is inside the noise.
- Where it differs from the bar: -12 dB +6.7% instead of +13.2%; -6 dB -0.6% instead of +1.3%; 0 dB +5.9% instead of
  +0.6%; +6 dB +5.1% instead of +0.3%.
- 4 phases from the start breaks the 3% limit at +6 dB; an opening of 0.9 s breaks it at -6 dB on fading.
- The turn to 2 phases is settled (22 samples a symbol, filter handed over in two known symbols); both joins are
  clean in width and peak.
- Part 1's width is inside by the project's measure (500 / 406 Hz, as today's signal). Open: the -12 dB shortfall,
  which is the 4-phase body's; four-part streams (round 4) did not win it back.
