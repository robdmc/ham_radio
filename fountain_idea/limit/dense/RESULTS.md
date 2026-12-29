# The dense opening: which shape, what it delivers, how long it should last (and a better body found on the way)

Track `calc`, round 2, 2026-12-28 23:50 to 2026-12-29 01:00 EST. SNR in 3 kHz against peak power. Bench: `limit/bench.py`,
128 bytes, bit/s = 1024 / mean airtime, compared with `8hs2-patient` on the same trials.

## The answer

**Two shapes came out of this, both today's pulse at 22 samples a symbol (363.6 symbols/s) through one 45-tap low-pass
filter, both read by today's receiver unchanged. 8 phases through the filter is the opening for strong listeners; 4
phases through the same filter is a better body than today's 8 phases from -6 to 0 dB, on every channel.**

| dense throughout, against today's 8 phases (fresh seeds, paired) | white -6 / -3 / 0 / +3 / +6 dB | fading -6 dB (measured / moderate / disturbed) | fading 0 dB | fading +6 dB |
|---|---|---|---|---|
| 8 phases through the filter (`g22`, 512 histories, ripple 0.90 dB) | -10 / +1 / **+10 / +12 / +21%** | -8 / -11 / -14% | +2 / +3 / 0% | **+14 / +17 / +15%** |
| 4 phases through the filter (`g22p4`, 64 histories, ripple 0.88 dB) | **+1 / +7 / +7** / 0 / -8% | +2 / 0 / +3% | **+7 / +4 / +5%** | +4 / -4 / -1% |

- **A search of today's size is enough, and nothing in the receiver changes.** On paper a 512-history search keeps all of
  the as-a-whole gain of the exact 32768-history one, provided its two symbols sit in the middle of the filter. In the
  receiver, a search of 4096 histories bought 3% at -6 dB and nothing above, for four times the work; a copy of the
  receiver that knows the filter (`cpmf.py`) is no better. The receiver simply takes the filter for an echo.
- **The 8-phase dense shape wins from -3 dB in white noise but only from about +3 dB on fading**, and each second of it
  costs a -6 dB listener 0.09-0.14 s and a -12 dB listener 0.18 s.
- **The 4-phase shape was not asked for and is the more useful find for typical paths**: it is the only thing tried
  that gains at 0 dB on fading (+4 to +7%), it costs nothing at -6 dB, and its search is 8 times smaller than today's.
  It gives out above +3 dB (2 bits a symbol) and below -8 dB (-4% at -9 dB, -6% at -12 dB).
- **Recommended stream: 8 phases filtered for 1.2 s, then 4 phases filtered, then 2 phases from about 3.7 s.** Up to
  3.7 s it is one carrier with one filter and one symbol rate; only the alphabet thins. The first two parts were built
  and measured as a real stream (`dense.modems:s84_12`, on the `splice` machinery, fresh seeds, against today's 8
  phases): **+17 / +8 / +9 / +3% at +6 / +3 / 0 / -3 dB in white noise, +11 to +16% at +6 dB and 0 to +7% at 0 dB on fading**;
  it costs -5% at -6 dB in white noise (-1 to -7% on fading) and -13% at -12 dB before any turn to 2 phases. From 0 dB up
  that is what the reckoning with free joins said; below -3 dB the real stream is up to 6 points worse than reckoned.
- **If listeners above +3 dB do not count, leave the 8-phase opening out**: 4 phases filtered from the start is +1 / +7 /
  +7% at -6 / -3 / 0 dB in white noise and +4 to +7% at 0 dB on fading, with nothing lost down to -6 dB.

## 1. Which shape survives a practical search (paper)

`reduced.py` -> `reduced.log`. A reduced search covers fewer symbols than the exact one; the symbols left out are averaged
over in its table and what that misses is counted as noise. White noise, known channel, 2500-6000 symbols, no known symbols,
no code loss. bit/s at -6 / -3 / 0 / +3 / +6 / +9 dB; today's 8hs2 is 425 / 538 / 642 / 737 / 790 / 800 as a whole and
366 / 492 / 607 / 714 / 785 / 800 one bit at a time in one pass.

| shape and search | histories | as a whole | gain over today | one bit at a time, one pass | gain over today |
|---|---|---|---|---|---|
| 8 phases through the filter (359/s, ripple 0.81 dB), exact | 32768 | 441 / 593 / 732 / 868 / 991 / 1063 | +4 / +10 / +14 / +18 / +25 / +33% | 327 / 481 / 637 / 782 / 924 / 1041 | -11 / -2 / +5 / +9 / +18 / +30% |
| the same, oldest symbol left out | 4096 | 431 / 582 / 723 / 859 / 988 / 1063 | +1 / +8 / +13 / +17 / +25 / +33% | 323 / 471 / 629 / 774 / 929 / 1052 | -12 / -4 / +4 / +8 / +18 / +32% |
| **the same, the middle two symbols** | **512** | **433 / 585 / 725 / 863 / 990 / 1066** | **+2 / +9 / +13 / +17 / +25 / +33%** | 332 / 481 / 631 / 778 / 932 / 1054 | -9 / -2 / +4 / +9 / +19 / +32% |
| the same, two oldest (or two newest) left out | 512 | 334 / 408 / 400 / 248 / fails | | | |
| 8 phases, rectangular glide, same filter (323/s, 1.08 dB) | 512 | 420 / 573 / 711 / 835 / 927 / 964 | -1 / +7 / +11 / +13 / +17 / +21% | 352 / 510 / 663 / 804 / 914 / 962 | -4 / +4 / +9 / +13 / +16 / +20% |
| 4 phases through the filter (367/s, 0.76 dB) | 64 | 433 / 571 / 673 / 725 / 735 / 735 | +2 / +6 / +5 / -2 / -7 / -8% | 378 / 525 / 647 / 719 / 735 / 735 | +3 / +7 / +6 / +1 / -6 / -8% |
| 16 phases through the filter (359/s, 0.82 dB) | 4096 | 436 / 588 / 730 / 872 / 1022 / 1175 | +2 / +9 / +14 / +18 / +29 / +47% | 303 / 441 / 583 / 728 / 887 / 1056 | -17 / -10 / -4 / +2 / +13 / +32% |

- All of the gain survives a 512-history search (differences between the first three rows are inside the 1% noise),
  but only if the filter is symmetric about the search's window. One-sided, it collapses.
- "With the loop" the limit is the as-a-whole column; one pass gets the last column. The real receiver landed on the
  one-pass figure at -6 dB (-10%) and between the two at 0 dB and above.
- The other two candidates of round 1 drop out. 8 phases with step 3/16 is no shape for strong listeners (+7% at -6 dB,
  nothing at 0 dB, a loss above). 16 phases with today's pulse measured 0% at 0 dB and +8% at +6 dB (tuning seeds; the
  `splice` track found the same), against +14% and +26% for the filtered 8 phases on the same trials.
- 16 phases through the filter only pass 8 phases above +6 dB, and need 4096 histories. Not built.

## 2. In the receiver

`limit/dense/modems.py:g22`. `explore/cpm.py` is untouched; see `CHANGES.md`.

- `KINDS["8hs22"] = (8, 22, 11, half sine, 2)`: 363.6 symbols/s, receiver at 727 Hz (2 samples a symbol), 512 histories.
- The sent samples pass `scipy.signal.firwin(45, 0.40 * 8000 / 22, fs=8000)`, applied with no delay.
- Width (`width.py`, the project's generator at 8 kHz, 400000 symbols): **485 / 496 / 496 Hz by density** at the three
  spectral resolutions (today's signal reads exactly the same three figures), **391 / 398 / 398 Hz by total power**.
  With cut-off 0.45, as in round 1, it reads 500 / 504 / 506 Hz: on the line, so 0.40 was taken.
- **Peak over mean 0.90 dB** on the bench's frames (0.86 dB over a long random run). The bench scales by peak, so it is paid.
- Known symbols, code, tries: as today (5 in 40, opening 20). First try possible at 1.18 s (today 1.61 s).

Variants tried on the tuning seeds (seed0 1000, 12 trials unless said; airtime s at -6 / 0 / +6 dB in white noise;
`8hs2-patient` 3.40 / 2.17 / 1.67):

| variant | white noise | fading at 0 dB, 24 trials (measured / disturbed; 8 phases 2.62 / 2.56) | verdict |
|---|---|---|---|
| `g22`, the one chosen | 3.77 / 1.91 / 1.33 | 2.53 / 2.54 | |
| `f22w`, search widened to 4096 histories (cut-off 0.45) | 3.61 / 1.88 / 1.32 (512 histories: 3.73 / 1.89 / 1.32) | | 3% at -6 dB only, 4x the work |
| `k22`, receiver knows the filter (`cpmf.py`) | 3.68 / 1.90 / 1.37 | 2.67 / 2.60 | no better |
| `k22w`, known filter and 4096 histories | | 2.68 / 2.56 | no better: a wider search does not help where echoes are |
| `g24`, 24 samples (333/s), gentler filter, ripple 0.63 dB | 3.76 / 2.01 / 1.40 | 2.58 / 2.46 | no better anywhere |
| `k24`, the same, known filter | 3.64 / 1.99 / 1.40 | 2.65 / 2.47 | no better |
| `r25`, rectangular glide, 320/s, ripple 1.15 dB | 3.89 / 1.98 / 1.42 | | worse |
| `g22p4`, 4 phases through the same filter, 64 histories | 3.37 / 1.98 / 1.77 | 2.47 / 2.40 | **better from -6 to 0 dB, see 3b** |
| `p16`, 16 phases, today's pulse and rate, 4096 histories | - / 2.17 / 1.54 | | worse |
| `raw22`, no filter: 676 Hz wide, NOT legal, for scale | - / 1.66 / 1.24 | | the filter costs half the gain at 0 dB |

## 3. Measured, fresh seeds (seed0 2000), dense throughout

`final.sh`, `final_b.sh`, `base.sh` -> `final.jsonl`; `plan.py` pairs the trials. All trials read, none wrong.

| channel | dB | trials | 8 phases, s | dense, s | bit/s, 8 phases | bit/s, dense | change (paired s.e.) |
|---|---|---|---|---|---|---|---|
| white | -12 | 24 | 8.65 | 10.57 | 118 | 97 | -18.2% (1.3) |
| white | -6 | 40 | 3.40 | 3.77 | 301 | 272 | -9.7% (0.8) |
| white | -3 | 40 | 2.58 | 2.55 | 396 | 401 | +1.3% (0.8) |
| white | 0 | 40 | 2.13 | 1.93 | 481 | 530 | **+10.0%** (0.8) |
| white | +3 | 40 | 1.79 | 1.59 | 573 | 643 | **+12.3%** (0.9) |
| white | +6 | 40 | 1.64 | 1.35 | 625 | 757 | **+21.1%** (0.7) |
| measured | -6 | 24 | 4.39 | 4.80 | 233 | 213 | -8.4% (1.3) |
| measured | 0 | 40 | 2.63 | 2.58 | 389 | 396 | +1.8% (2.9) |
| measured | +6 | 40 | 2.03 | 1.78 | 505 | 576 | **+13.9%** (2.5) |
| moderate | -6 | 24 | 4.58 | 5.15 | 224 | 199 | -11.2% (1.7) |
| moderate | 0 | 40 | 2.52 | 2.44 | 406 | 420 | +3.4% (1.1) |
| moderate | +6 | 40 | 1.84 | 1.58 | 556 | 649 | **+16.8%** (1.6) |
| disturbed | -6 | 24 | 4.58 | 5.31 | 224 | 193 | -13.9% (2.8) |
| disturbed | 0 | 40 | 2.52 | 2.52 | 407 | 406 | -0.3% (1.5) |
| disturbed | +6 | 40 | 1.86 | 1.62 | 551 | 630 | **+14.5%** (1.4) |

- **Where it starts to win**: -3 dB in white noise; between 0 and +3 dB on fading (at 0 dB mean the signal spends its
  fades as a -6 dB signal, where dense loses).
- White noise delivers about three quarters of the paper's gain (+13 / +17 / +25% at 0 / +3 / +6 dB). At +6 dB today's
  signal already reads at its first possible try (1.61-1.64 s), so there the gain is the faster symbols and nothing else.
- **What a dense second costs a weaker listener** (1 - airtime of 8 phases / airtime of dense): 0.10 s at -6 dB in white
  noise, 0.09 / 0.11 / 0.14 s at -6 dB on measured / moderate / disturbed, 0.18 s at -12 dB in white noise.
- Why it loses at -6 dB although it carries 2% more there as a whole: the filter's memory hurts a one-bit-at-a-time
  reading (-9% on paper, -10% measured), and the receiver's loop does not win that back. The ripple is not the cause:
  the gentler filter (`g24`, 0.63 dB) loses the same 10% at -6 dB.

## 3b. Four phases through the same filter (`g22p4`): a better body from -6 to 0 dB

`KINDS["4hs22"] = (4, 22, 11, half sine, 2)` and the same 45-tap filter; 64 histories; **485 / 484 / 486 Hz by density,
391 Hz by total power, peak over mean 0.88 dB** on the bench (0.82 dB over a long run). On paper (section 1, the 4-phase
row) it carries +2 / +6 / +5% as a whole and +3 / +7 / +6% one bit at a time at -6 / -3 / 0 dB, and falls behind above +3
dB. `final4_a.sh`, `final4_b.sh` -> `final.jsonl`; `plan2.py`. Fresh seeds (seed0 2000), dense throughout, all read, none
wrong. The last four columns are a stream that is 8 phases filtered for T seconds and 4 phases filtered after, joins
costing nothing, against today's 8 phases throughout.

| channel | dB | trials | 8 phases, s | 4 phases filtered, s | bit/s 8 phases | bit/s 4 filtered | change (paired s.e.) | 8 filtered 1.0 s, then 4 filtered | 1.2 s | 1.4 s | 1.9 s |
|---|---|---|---|---|---|---|---|---|---|---|---|
| white | -12 | 24 | 8.65 | 9.20 | 118 | 111 | -6.1% (1.6) | -7.3% | -7.6% | -7.8% | -8.5% |
| white | -9 | 24 | 5.09 | 5.31 | 201 | 193 | -4.2% (1.1) |  |  |  |  |
| white | -6 | 40 | 3.40 | 3.36 | 301 | 305 | +1.3% (0.9) | -1.8% | -2.4% | -3.0% | -4.5% |
| white | -3 | 40 | 2.58 | 2.43 | 396 | 422 | +6.6% (0.7) | +4.5% | +4.1% | +3.7% | +2.7% |
| white | 0 | 40 | 2.13 | 1.98 | 481 | 517 | +7.4% (1.0) | +8.8% | +9.1% | +9.4% | +10.1% |
| white | +3 | 40 | 1.79 | 1.79 | 573 | 572 | -0.2% (0.5) | +7.4% | +9.1% | +10.8% | +12.3% |
| white | +6 | 40 | 1.64 | 1.77 | 625 | 577 | -7.7% (0.3) | +12.1% | +17.2% | +21.0% | +21.1% |
| measured | -6 | 24 | 4.39 | 4.33 | 233 | 237 | +1.6% (1.4) | -0.7% | -1.2% | -1.6% | -2.7% |
| measured | 0 | 40 | 2.63 | 2.46 | 389 | 417 | +7.1% (2.1) | +7.0% | +6.9% | +6.9% | +6.4% |
| measured | +6 | 40 | 2.03 | 1.95 | 505 | 524 | +3.7% (3.1) | +13.5% | +15.7% | +16.9% | +16.4% |
| moderate | -6 | 24 | 4.58 | 4.56 | 224 | 224 | +0.4% (1.4) | -2.0% | -2.5% | -2.9% | -4.0% |
| moderate | 0 | 40 | 2.52 | 2.42 | 406 | 423 | +4.3% (1.0) | +4.8% | +4.9% | +5.0% | +4.9% |
| moderate | +6 | 40 | 1.84 | 1.91 | 556 | 535 | -3.7% (1.0) | +9.8% | +12.9% | +15.2% | +16.8% |
| disturbed | -6 | 24 | 4.58 | 4.45 | 224 | 230 | +2.8% (1.4) | -0.4% | -1.1% | -1.7% | -3.2% |
| disturbed | 0 | 40 | 2.52 | 2.39 | 407 | 429 | +5.4% (0.8) | +3.6% | +3.2% | +2.9% | +2.0% |
| disturbed | +6 | 40 | 1.86 | 1.88 | 551 | 546 | -0.8% (1.1) | +9.0% | +11.2% | +13.4% | +14.6% |

(Fading cells at -6 dB pair the first 24 trials, as far as the 8-phase filtered run went.)

- It beats today's 8 phases at -6, -3 and 0 dB on every channel, is level at +3 dB, and at +6 dB loses 8% in white
  noise and is level on fading. Its first possible try is at 1.77 s (today 1.61 s), which is all of the +6 dB loss.
- At 0 dB on fading it gains where the 8-phase filtered shape does not: in a fade a 4-phase signal is not behind.
- Below -8 dB it is behind today's 8 phases (-4% at -9 dB, -6% at -12 dB) and far behind 2 phases, so the turn to 2
  phases stays.

## 4. How long the opening should last, and the three-part stream

`plan.py` works out, trial by trial, the airtime of "dense for T seconds, then today's 8 phases" from the two measured
airtimes, each part delivering at its own steady pace and the join costing nothing: the best a splice can do. Change in
rate against 8 phases throughout:

| cell | T = 1.0 s | 1.2 s | 1.4 s | 1.6 s | 1.9 s | 2.2 s | dense throughout |
|---|---|---|---|---|---|---|---|
| white -12 dB | -2.0% | -2.4% | -2.8% | -3.2% | -3.8% | -4.4% | -18.2% |
| white -6 dB | -2.7% | -3.3% | -3.8% | -4.3% | -5.1% | -5.8% | -9.7% |
| white -3 dB | +0.6% | +0.7% | +0.8% | +0.9% | +1.1% | +1.2% | +1.3% |
| white 0 dB | +5.0% | +6.1% | +7.2% | +8.3% | +9.9% | +10.0% | +10.0% |
| white +3 dB | +7.5% | +9.1% | +10.8% | +12.3% | +12.3% | +12.3% | +12.3% |
| white +6 dB | +14.9% | +18.4% | +21.1% | +21.1% | +21.1% | +21.1% | +21.1% |
| measured -6 dB | -1.9% | -2.2% | -2.6% | -3.0% | -3.5% | -4.0% | -8.4% |
| measured 0 dB | +2.2% | +2.7% | +3.2% | +3.6% | +3.8% | +3.8% | +1.8% |
| measured +6 dB | +9.1% | +11.2% | +12.5% | +13.1% | +13.4% | +13.6% | +13.9% |
| moderate -6 dB | -2.3% | -2.7% | -3.1% | -3.6% | -4.2% | -4.8% | -11.2% |
| moderate 0 dB | +2.0% | +2.4% | +2.8% | +3.1% | +3.4% | +3.6% | +3.4% |
| moderate +6 dB | +10.9% | +13.4% | +15.3% | +16.4% | +16.7% | +16.8% | +16.8% |
| disturbed -6 dB | -2.6% | -3.1% | -3.6% | -4.1% | -4.8% | -5.5% | -13.9% |
| disturbed 0 dB | +0.3% | +0.4% | +0.5% | +0.6% | +0.6% | +0.6% | -0.3% |
| disturbed +6 dB | +9.0% | +11.0% | +12.9% | +14.1% | +14.5% | +14.5% | +14.5% |

That table is the opening in front of TODAY's 8 phases. In front of the 4-phase filtered body (section 3b's last four
columns) the opening costs weak listeners less and is worth more, because the body no longer loses at 0 dB.

**Recommended stream**

1. **0 to 1.2 s: 8 phases through the filter** (`g22`; 436 symbols, known symbols as today). 1.2 s is just past the
   first possible try (1.18 s). +6 dB listeners finish at 1.35 s in white noise, so 1.4 s gives them 4 points more
   (+21% instead of +17%) and costs -6 dB listeners half a point more; 1.0 s gives +12% at +6 dB. If listeners above
   +3 dB do not count on the paths that matter, drop this part: the 4-phase body alone is +7% at 0 dB and +1% at -6 dB.
2. **1.2 s to about 3.7 s: 4 phases through the same filter** (`g22p4`). Same symbol rate, same filter, same receiver
   sample rate as part 1: at this join only the alphabet changes, and the path the receiver fits (channel and filter
   together) runs straight on.
3. **From about 3.7 s: 2 phases** (`2rc3`, 400 symbols/s, no filter). `splice` chose 3.5 s for this turn behind today's
   8 phases; behind parts 1 and 2 a -6 dB listener finishes at about 3.5 s (3.36 s of the body, plus 0.1 s the opening
   sets it back), so the turn moves to about 3.7 s.

Against today's 8 phases throughout, joins costing nothing (T = 1.2 s): white noise +17 / +9 / +9 / +4 / -2% at
+6 / +3 / 0 / -3 / -6 dB; measured +16 / +7 / -1% at +6 / 0 / -6 dB; moderate +13 / +5 / -3%; disturbed +11 / +3 / -1%.
A -12 dB listener loses about 0.4 s of its roughly 8 s (the first 3.7 s deliver 0.18 s less per second in part 1 and
0.06 s less per second in part 2), against the two-part stream `splice` already has.

For whoever splices it:

- The filter covers parts 1 and 2 and stops at the turn to 2 phases. Run it over the whole stream and keep its output up to
  that turn, or fade over one symbol; the power steps by under 1 dB there.
- Parts 1 and 2 run the receiver at 727 Hz (22 samples thinned by 11), part 3 at 800 Hz. The five path copies are
  1.375 ms apart before the turn to 2 phases and 1.25 ms after, so one path fit across that turn must resample the path
  or fit the two sides separately.
- Receiver untouched (`g22`, `g22p4`), the path the fit sees in parts 1 and 2 includes the filter, so it CHANGES at the
  turn to 2 phases (not between parts 1 and 2).
  With `cpmf.py` (`k22`: filter in the table, `rippled()` for the power) the path is the channel alone and runs on.
  The two measured the same in white noise; on measured paths at 0 dB `k22` was 5% slower than `g22` and on disturbed 2% (24 trials, tuning seeds). Which splices better was not tried.
- Any receiver whose table holds a filtered signal needs change 4 of `CHANGES.md` (the power of a sample is not 1).

## 5. The first two parts as a real stream (`s84_12`)

`modems.py:s84_12`: the `splice` track's `limit/splice/cpms.py`, untouched, with the two kinds added at run time, the plan
`(("8hs22", 1.2), ("4hs22", None))` and the filter over the whole sent stream (the part ends on the known run nearest
1.2 s; one path fit and one noise track over both parts). `s8` and `s4` (one part each) reproduce `g22` and `g22p4` trial
by trial. `stream_a.sh`, `stream_b.sh` -> `final.jsonl`; `plan3.py`. Fresh seeds (seed0 2000), against `8hs2-patient` on the
same trials; "reckoned" is section 3b's figure for T = 1.2 s with joins that cost nothing.

| channel | dB | trials | 8 phases, s | stream, s | bit/s 8 phases | bit/s stream | change (paired s.e.) | reckoned, joins free | unread |
|---|---|---|---|---|---|---|---|---|---|
| white | -12 | 24 | 8.65 | 9.89 | 118 | 104 | -12.6% (1.7) | -7.6% | 0 |
| white | -6 | 40 | 3.40 | 3.58 | 301 | 286 | -5.1% (0.7) | -2.4% | 0 |
| white | -3 | 40 | 2.58 | 2.50 | 396 | 410 | +3.4% (0.8) | +4.1% | 0 |
| white | 0 | 40 | 2.13 | 1.96 | 481 | 523 | +8.7% (1.0) | +9.1% | 0 |
| white | +3 | 40 | 1.79 | 1.66 | 573 | 618 | +7.9% (0.7) | +9.1% | 0 |
| white | +6 | 40 | 1.64 | 1.40 | 625 | 730 | +16.7% (0.9) | +17.2% | 0 |
| measured | -6 | 24 | 4.39 | 4.45 | 233 | 230 | -1.3% (1.2) | -1.2% | 0 |
| measured | 0 | 40 | 2.63 | 2.46 | 389 | 415 | +6.8% (2.4) | +6.9% | 0 |
| measured | +6 | 40 | 2.03 | 1.76 | 505 | 583 | +15.5% (3.0) | +15.7% | 0 |
| moderate | -6 | 24 | 4.58 | 4.92 | 224 | 208 | -7.0% (1.7) | -2.5% | 0 |
| moderate | 0 | 40 | 2.52 | 2.42 | 406 | 423 | +4.1% (1.1) | +4.9% | 0 |
| moderate | +6 | 40 | 1.84 | 1.65 | 556 | 621 | +11.8% (1.9) | +12.9% | 0 |
| disturbed | -6 | 24 | 4.58 | 4.93 | 224 | 208 | -7.2% (3.0) | -1.1% | 0 |
| disturbed | 0 | 40 | 2.52 | 2.51 | 407 | 409 | +0.4% (1.5) | +3.2% | 0 |
| disturbed | +6 | 40 | 1.86 | 1.67 | 551 | 613 | +11.4% (1.2) | +11.2% | 0 |

- From -3 dB up the real stream delivers what was reckoned to within a point (disturbed at 0 dB falls 3 points short).
- Below -3 dB it is 3-6 points worse than reckoned in white noise and on moderate and disturbed fading (not on the
  measured paths): a weak listener pays more for
  the 8-phase opening than its steady pace suggests. This stream has no 2-phase part; with the turn to 2 phases a
  -12 dB listener's loss is confined to the first 3.7 s.
- Not built: the turn to 2 phases behind it (receiver sample rate 727 -> 800 Hz, filter ends), and openings other than 1.2 s.

## Not settled

- The turn from the filtered carrier to 2 phases (sample rate and filter both change there), and its cost; the 8 -> 4
  join is measured (section 5). `plan.py` and `plan2.py` assume joins cost nothing. `splice` found a real two-part stream keeps about 60%
  of the ideal gain at the weak end.
- Why fading at 0 dB gives so little. A wider search, a known filter and a gentler filter did not help (tuning seeds,
  24 trials a cell), so it is not the echoes meeting the filter; the likeliest cause is the time spent in fades, and
  the 4-phase shape, which is not behind at -6 dB, does gain there.
- The dense shape with the weak-signal loop of `iterate` and the give-up rule of `code`: run here only with the receiver
  as built, give-up rule off.
- 16 phases through the filter (paper: better than 8 phases only above +6 dB); nothing above +6 dB was measured.
- The 4-phase filtered shape at -15 dB and on `quiet`; with 24 samples or another cut-off; with the known runs thinned.
- Messages other than 128 bytes. A longer message needs a proportionally longer opening for the same listeners.

## Files (all in `limit/dense/`)

`reduced.py` -> `reduced.log`, `reduced.jsonl` (paper, section 1); `modems.py` (bench factories); `build.py` -> `cpmf.py`,
`CHANGES.md`; `width.py`; `tune1.sh` .. `tune6.sh` -> `tune.jsonl`, `tune*.log` (tuning seeds); `final.sh`, `final_b.sh`,
`base.sh`, `final4_a.sh`, `final4_b.sh` -> `final.jsonl`, `final*.log`, `base*.log` (fresh seeds); `plan.py`, `plan2.py` (pairing,
and the stream's parts); `tune7.sh` (the 4-phase shape's first look); `stream_a.sh`, `stream_b.sh`, `plan3.py` (the real two-part stream).
Run: `uv run --with numba --with numpy --with scipy python limit/bench.py --modem dense.modems:g22 --channel awgn --snr=0 --trials 8`.

## TL;DR

- Two shapes, one carrier: today's pulse at 22 samples a symbol through a 45-tap low-pass, 8 phases (496 Hz, 0.90 dB,
  512 histories) or 4 phases (486 Hz, 0.88 dB, 64 histories); today's receiver, nothing changed.
- 8 phases filtered, fresh seeds: white -10 / +1 / +10 / +12 / +21% at -6 / -3 / 0 / +3 / +6 dB; fading +14 to +17% at +6 dB,
  0 to +3% at 0 dB, -8 to -14% at -6 dB. For strong listeners only.
- 4 phases filtered: white +1 / +7 / +7 / 0 / -8% at the same strengths; fading +4 to +7% at 0 dB, 0 to +3% at -6 dB, level
  at +6 dB; -4 / -6% at -9 / -12 dB. A better body than today's 8 phases between -6 and 0 dB.
- Stream: 8 filtered for 1.2 s, 4 filtered to about 3.7 s, then 2 phases. The first two parts measured as a real stream:
  white +17 / +8 / +9 / +3 / -5% at +6 / +3 / 0 / -3 / -6 dB; fading +11 to +16% at +6 dB, 0 to +7% at 0 dB, -1 to -7% at
  -6 dB. Without the 8-phase opening: nothing lost down to -6 dB, nothing gained above +3 dB.
- Not settled: the turn to 2 phases behind the filtered carrier, the 4-phase shape at -15 dB, and why 8 phases filtered
  gain nothing at 0 dB on fading.
