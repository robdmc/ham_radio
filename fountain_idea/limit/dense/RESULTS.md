# The dense opening: which shape, what it delivers, how long it should last

Track `calc`, round 2, 2026-12-28 23:50 to 2026-12-29 00:50 EST. SNR in 3 kHz against peak power. Bench: `limit/bench.py`,
128 bytes, bit/s = 1024 / mean airtime, compared with `8hs2-patient` on the same trials.

## The answer

**The shape that survives is today's 8 phases and pulse at 22 samples a symbol (363.6 symbols/s) through a 2-symbol
low-pass filter, read by today's receiver unchanged with today's 512 histories (`dense.modems:g22`).** Dense throughout,
it wins from -3 dB in white noise (+10% at 0 dB, +12% at +3, +21% at +6) but on fading channels only from about +3 dB
(0 to +3% at 0 dB, +14 to +17% at +6 dB), and it loses 8-18% below -3 dB.

- **A search of today's size is enough.** On paper a 512-history search keeps all of the as-a-whole gain of the exact
  32768-history one, provided its two symbols sit in the middle of the filter. In the receiver, widening the search to
  4096 histories bought 3% at -6 dB and nothing at 0 and +6 dB for four times the work.
- **No receiver change is needed.** The receiver is not told about the filter; its path fit takes it for an echo. A copy
  that knows the filter (`cpmf.py`) is no better.
- **As an opening it is a trade.** 1.4 s of dense stream, then today's 8 phases, is worth +21% at +6 dB, +11% at +3 and
  +7% at 0 dB in white noise, +12 to +15% at +6 dB and 0 to +3% at 0 dB on fading, and costs listeners at -6 and -12 dB
  3-4%. It pays only if listeners at +3 dB and above count.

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
| `k22w`, known filter and 4096 histories | | K22W | K22WV |
| `g24`, 24 samples (333/s), gentler filter, ripple 0.63 dB | 3.76 / 2.01 / 1.40 | 2.58 / 2.46 | no better anywhere |
| `k24`, the same, known filter | 3.64 / 1.99 / 1.40 | 2.65 / 2.47 | no better |
| `r25`, rectangular glide, 320/s, ripple 1.15 dB | 3.89 / 1.98 / 1.42 | | worse |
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

## 4. How long the opening should last, and the three-part stream

`plan.py` works out, trial by trial, the airtime of "dense for T seconds, then today's 8 phases" from the two measured
airtimes, each part delivering at its own steady pace and the join costing nothing: the best a splice can do. Change in
rate against 8 phases throughout:

| cell | T = 1.0 s | 1.2 s | **1.4 s** | 1.6 s | 1.9 s | 2.2 s | dense throughout |
|---|---|---|---|---|---|---|---|
| white -12 dB | -2.0% | -2.4% | **-2.8%** | -3.2% | -3.8% | -4.4% | -18.2% |
| white -6 dB | -2.7% | -3.3% | **-3.8%** | -4.3% | -5.1% | -5.8% | -9.7% |
| white -3 dB | +0.6% | +0.7% | **+0.8%** | +0.9% | +1.1% | +1.2% | +1.3% |
| white 0 dB | +5.0% | +6.1% | **+7.2%** | +8.3% | +9.9% | +10.0% | +10.0% |
| white +3 dB | +7.5% | +9.1% | **+10.8%** | +12.3% | +12.3% | +12.3% | +12.3% |
| white +6 dB | +14.9% | +18.4% | **+21.1%** | +21.1% | +21.1% | +21.1% | +21.1% |
| measured -6 dB | -1.9% | -2.2% | **-2.6%** | -3.0% | -3.5% | -4.0% | -8.4% |
| measured 0 dB | +2.2% | +2.7% | **+3.2%** | +3.6% | +3.8% | +3.8% | +1.8% |
| measured +6 dB | +9.1% | +11.2% | **+12.5%** | +13.1% | +13.4% | +13.6% | +13.9% |
| moderate -6 dB | -2.3% | -2.7% | **-3.1%** | -3.6% | -4.2% | -4.8% | -11.2% |
| moderate 0 dB | +2.0% | +2.4% | **+2.8%** | +3.1% | +3.4% | +3.6% | +3.4% |
| moderate +6 dB | +10.9% | +13.4% | **+15.3%** | +16.4% | +16.7% | +16.8% | +16.8% |
| disturbed -6 dB | -2.6% | -3.1% | **-3.6%** | -4.1% | -4.8% | -5.5% | -13.9% |
| disturbed 0 dB | +0.3% | +0.4% | **+0.5%** | +0.6% | +0.6% | +0.6% | -0.3% |
| disturbed +6 dB | +9.0% | +11.0% | **+12.9%** | +14.1% | +14.5% | +14.5% | +14.5% |

**Recommended: T = 1.4 s, if a dense opening is wanted at all.** It is just past where +6 dB listeners finish (1.35 s in
white noise; the first try is at 1.18 s), so they keep the whole gain; longer buys the 0 dB listener 2-3 points more in
white noise and nothing on fading, and costs every weaker listener another point. The honest summary of the trade at
1.4 s: +12 to +21% at +6 dB, +11% at +3 dB, +7% (white) or 0 to +3% (fading) at 0 dB, -3 to -4% at -6 and -12 dB.
If listeners above +3 dB are rare on the paths that matter, leave it out.

The three-part stream:

1. **0 to 1.4 s: dense** (`g22`: 8 phases, 22 samples a symbol, the 45-tap filter): 509 symbols, known symbols as today.
2. **1.4 s to about 3.7 s: today's 8 phases.** `splice` found 3.5 s for the turn to 2 phases; a 1.4 s dense opening sets
   a -6 dB listener back 0.15 s, so the turn should move by about that much to let that listener finish first.
3. **After that: 2 phases** (`2rc3`, 400 symbols/s).

For whoever splices it:

- The filter belongs to the dense part only. Run the filter over the whole stream and keep its output up to the join, or
  fade over one symbol; the power steps by under 1 dB there.
- The dense part runs the receiver at 727 Hz (22 samples thinned by 11), the other parts at 800 Hz. The five path copies
  are 1.375 ms apart in the first part and 1.25 ms after, so one path fit across the join must resample the path or fit
  the parts separately.
- Receiver untouched (`g22`), the path the fit sees in the dense part includes the filter, so it CHANGES at the join.
  With `cpmf.py` (`k22`: filter in the table, `rippled()` for the power) the path is the channel alone and runs on.
  The two measured the same in white noise; on measured paths at 0 dB `k22` was 5% slower than `g22` and on disturbed 2% (24 trials, tuning seeds). Which splices better was not tried.
- Any receiver whose table holds a filtered signal needs change 4 of `CHANGES.md` (the power of a sample is not 1).

## Not settled

- The splice itself, and the join's cost; `plan.py` assumes none. `splice` found a real two-part stream keeps about 60%
  of the ideal gain at the weak end.
- Why fading at 0 dB gives so little. A wider search, a known filter and a gentler filter did not help (tuning seeds,
  24 trials a cell), so it is not the echoes meeting the filter; the likeliest cause is the time spent in fades.
- The dense shape with the weak-signal loop of `iterate` and the give-up rule of `code`: run here only with the receiver
  as built, give-up rule off.
- 16 phases through the filter (paper: better than 8 phases only above +6 dB); nothing above +6 dB was measured.
- Messages other than 128 bytes. A longer message needs a proportionally longer opening for the same listeners.

## Files (all in `limit/dense/`)

`reduced.py` -> `reduced.log`, `reduced.jsonl` (paper, section 1); `modems.py` (bench factories); `build.py` -> `cpmf.py`,
`CHANGES.md`; `width.py`; `tune1.sh` .. `tune6.sh` -> `tune.jsonl`, `tune*.log` (tuning seeds); `final.sh`, `final_b.sh`,
`base.sh` -> `final.jsonl`, `final*.log`, `base.log` (fresh seeds); `plan.py` (pairing and the opening's length).
Run: `uv run --with numba --with numpy --with scipy python limit/bench.py --modem dense.modems:g22 --channel awgn --snr=0 --trials 8`.

## TL;DR

- Shape: today's 8 phases at 22 samples a symbol through a 45-tap low-pass; 496 Hz by density, 398 Hz by total power,
  peak over mean 0.90 dB; today's receiver and 512 histories, nothing changed.
- Dense throughout, fresh seeds: white noise -10 / +1 / +10 / +12 / +21% at -6 / -3 / 0 / +3 / +6 dB; fading -8 to -14% at
  -6 dB, 0 to +3% at 0 dB, +14 to +17% at +6 dB.
- It starts to win at -3 dB in white noise and between 0 and +3 dB on fading; a dense second costs a -6 dB listener
  0.09-0.14 s and a -12 dB listener 0.18 s.
- Opening of 1.4 s if wanted: +12 to +21% at +6 dB, at most +7% at 0 dB, -3 to -4% for weak listeners. Then 8 phases to
  about 3.7 s, then 2 phases.
- Not settled: the splice and its join, and why fading at 0 dB gives so little.
