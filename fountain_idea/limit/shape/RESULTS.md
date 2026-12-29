# A constant-power shape for the whole-signal reader: none beats today's 8 phases

Track `calc`, round 5, 2026-12-29 03:20-04:25 EST. SNR in 3 kHz against peak power; all shapes here are constant power.
Receiver: the 64-valued code on the combined modem, a snapshot of `limit/nonbin/modem.py` and `nb.py` as committed
(02596ad) kept in `limit/shape/nbmodem.py`, `nbcode.py` (the track was editing its files during these runs).

## The answer

**No.** On paper there is a constant-power shape, readable by a search of today's size, that carries more than today's
8 phases at every strength as a whole (+1 to +3% up to -6 dB, +4 to +5% at 0 dB, +9 to +14% at +6 dB). In the receiver
with the 64-valued code the best legal one gives +2 to +3% at +6 dB and loses 1.5 to 2% at -6 and 0 dB in white noise.
Nothing to hand to the integrator; today's 8 phases stay.

- **Why the paper gain does not arrive**: the code swaps symbols with the search, so its loop starts from a
  one-symbol-at-a-time reading, and every shape that carries more as a whole does it with a longer pulse, which makes
  that starting reading worse (-1 to -5% up to 0 dB). The receiver lands near the starting reading, not the limit.
- **The larger steps of round 1** (step 3/16, 1/6, 1/4 with 8 phases; 3/8 with 4) fail the test set for this round on
  paper already: above today's up to -6 dB (+2 to +7%), below it at +6 dB (-4 to -13%), and a search of today's size
  takes back most of the gain. They are also not a `KINDS` line (the receiver's table needs a step of 1/phases).
- **The width rule decides which long pulse is legal**: the denser ones read 516 Hz on some half-second pieces.

## 1. On paper

`paper.py`, `paper2.py`, `paper3.py` -> `paper.log`, `paper3.log`. As a whole, through the search named; percent against
today's 8 phases (195 / 426 / 643 / 790 bit/s at -12 / -6 / 0 / +6 dB; one symbol at a time 168 / 386 / 610 / 786).

| shape (8 phases) | symbols/s | search | as a whole | one symbol at a time |
|---|---|---|---|---|
| step 3/16, Gaussian x3 | 232 | 1024 histories | +2.1 / +3.9 / -4.4 / -12.8% | |
| step 1/6, Gaussian x3 | 250 | exact, 3072 | +4.9 / +6.6 / +2.7 / -5.3% | |
| step 1/6, Gaussian x3 | 250 | 384 | +0.4 / +2.0 / -5.0 / -9.5% | |
| step 5/32, Gaussian x3 | 260 | 2048 | +2.1 / +3.7 / -0.8 / -4.1% | |
| step 1/8, Gaussian 0.3 x3 | 296 | exact, 4096 | +1.1 / +2.2 / +3.6 / +9.2% | |
| step 1/8, Gaussian 0.3 x3 | 296 | 512 | -0.3 / +0.6 / 0.0 / +4.1% | |
| step 1/8, raised cosine x3 | 307 | exact, 4096 | +1.2 / +2.4 / +3.8 / +11.2% | |
| step 1/8, raised cosine x4 | 359 | 4096 | +1.7 / +2.7 / +2.3 / +10.8% | |
| step 1/8, Gaussian 0.25 x4 | 326 | 4096 | +2.2 / +4.4 / +6.1 / +15.1% | |
| **step 1/8, Gaussian 0.25 x4** | 326 | **512, the middle two symbols** | **+1.5 / +3.4 / +5.2 / +14.3%** | |
| step 1/8, Gaussian 0.23 x4, 24 samples | 333 | 512, middle | +1.2 / +3.1 / +3.8 / +12.8% | -5.4 / -3.2 / -5.0 / +0.9% |
| step 1/8, Gaussian 0.28 x4, 26 samples | 308 | 512, middle | +1.4 / +3.2 / +4.4 / +11.5% | -2.0 / -0.1 / +0.1 / +8.0% |
| step 1/8, Gaussian 0.30 x4, 27 samples | 296 | 512, middle | +1.1 / +2.3 / +3.4 / +8.8% | -1.3 / +0.1 / +0.4 / +7.0% |
| **step 1/8, Gaussian 0.32 x4, 28 samples (`8g28`)** | 286 | 512, middle | +0.7 / +1.4 / +2.1 / +5.9% | -0.8 / +0.1 / +0.2 / +5.0% |
| step 1/8, Gaussian 0.35 x4, 29 samples | 276 | 512, middle | +0.5 / +0.8 / +1.2 / +3.1% | 0.0 / +0.6 / +0.5 / +2.9% |

A 4-symbol Gaussian glide keeps almost all of its turn in its middle two symbols, so a 512-history search placed there
misses only -27 to -38 dB of the signal: today's search size is enough, 4096 histories do not pay.

## 2. Width

`width5.py`. Long random run by density at three resolutions and by total power; then 0.62 s pieces of 300 frames by the
project's measure (1024-sample segments), by density / total power, at 0 s, 2 s and 5 s into the frame.

| shape | long run | half-second pieces | verdict |
|---|---|---|---|
| today, 8hs2 | 485 / 497 / 497 Hz; 376-382 Hz | 500 / 406, 500 / 391, 500 / 391 | |
| `8g24`: Gaussian 0.23 x4, 24 samples | 485 / 497 / 497; 390 | 500 / 406, 500 / 406, 516 / 406 | outside on one piece |
| `8g27`: Gaussian 0.30 x4, 27 samples | 485 / 497 / 499; 383-390 | 516 / 391, 500 / 391, 500 / 391 | outside on the opening piece |
| `8g28`: Gaussian 0.32 x4, 28 samples | 485 / 493 / 491; 375-380 | 500 / 391, 500 / 391, 500 / 391 | inside, as today's |

## 3. In the receiver

`kinds.py`: `8g28` = 8 phases, step 1/8, Gaussian glide (BT 0.32) over 4 symbols, 28 samples a symbol (285.7 symbols/s),
receiver at 1143 Hz with 4 samples a symbol, 512 histories. The glide starts one symbol before the symbol's own
interval so that the table's two tones are the two in mid-glide; `area`, `spliced` and `table` of `limit/final/stream.py`
get a second branch at run time for such kinds, nothing is edited. Plan `(("8g28", None),)`, code `nb`, its own give-up
rule and skipping (`shape.kinds:g28`); the reference is the same receiver on today's 8 phases (`nb_const` of
`limit/nonbin/out/grid.jsonl`). `limit/bench.py`, seed0 2000, 24 trials a cell, paired trial by trial.

| against `nb` on the same trials | white | measured | moderate | disturbed |
|---|---|---|---|---|
| -12 dB | -0.4% +-1.2 (7.65 s against 7.62) | | | |
| -6 dB | -1.9% +-0.9 (3.43 against 3.36) | -1.5% +-1.4 (4.36 against 4.30) | | |
| 0 dB | -1.5% +-0.8 (2.19 against 2.16) | | | |
| +6 dB | +3.0% +-0.5 (1.59 against 1.63) | -44% (one trial counted unread; +0.3% without it) | +3.2% +-0.9 (1.87 against 1.93) | +2.4% +-1.4 (1.82 against 1.86) |

- Eight cells of the 16, 192 trials; stopped there because the answer was plain: a loss of 0.4 to 1.9% at every strength
  up to 0 dB, a gain of 2.4 to 3.2% at +6 dB. By the rule it fails: one cell is far past the 3% limit, and with that
  trial left out the four strengths in white noise average -0.2% (the eight cells run, half of them at +6 dB, +0.5%).
- The unread trial (`measured`, +6 dB, seed 2007): the receiver read the message at 1.74 s, but the bench's check, which
  decodes again with the audio cut 20 ms after that, did not; with 100 ms more audio the same try reads. The two runs
  see the same samples to the 16th decimal and part ways after the first pass: a try on the edge. The bench counts
  such a claim as unread (40 s). It happened once in 192 trials here and never in the 720 trials of `nb` on today's
  8 phases.

First looks on the tuning seeds (seed0 1000, white noise): `8g24` 2.18 s at 0 dB and 1.57 s at +6 dB against 2.13-2.15 and
1.61 s (4 trials): -2% and +3%; `8g27` 1.53 s at +6 dB (16 trials): +5%.

## Not done

- A receiver for steps other than 1/phases. On paper it would not pass this round's test either.
- The group search of the `nonbin` track (pairs of symbols on one trellis): it is the one change that would move the
  starting reading towards the as-a-whole one, and with it the long pulse might pay. Not tried.
- The 16 cells in full: stopped once the white-noise cells and the +6 dB cells showed no win.

## Files (all in `limit/shape/`)

`paper.py`, `paper2.py`, `paper3.py` (paper), `kinds.py` (the long-pulse kinds and factories), `nbmodem.py`, `nbcode.py`
(snapshot of the receiver), `width5.py`, `t5.sh` -> `runs.jsonl`, `grid5.py` (the table).

## TL;DR

- No constant-power shape beats today's 8 phases with the 64-valued code.
- On paper a 4-symbol Gaussian glide read by today's 512 histories carries +1 to +5% more up to 0 dB and +9 to +14% at
  +6 dB as a whole.
- In the receiver the legal version gives +2 to +3% at +6 dB and -1.5 to -2% at -6 and 0 dB in white noise: the loop
  starts from a one-symbol-at-a-time reading, which longer pulses make worse.
- Larger steps fail on paper at +6 dB and are not a `KINDS` line.
