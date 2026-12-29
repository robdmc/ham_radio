
"Histories per symbol" is the size of the search that reads the signal exactly (today: 512). "Symbols run" is the
length of the fresh-seed run behind the row; standard errors are in `final.log` / `final2.log` (about 0.3% at 100000
symbols, 0.5% at 30000, 1% at 8000; at -18 dB up to 1.5%). The 2-phase half-sine row reads 500 Hz only because its skirt
lobe at +-320 Hz sits 0.1 dB under the line; at finer resolution it reads up to 692 Hz (`width_check2.py`).

## Worth building, ranked

**1. Two phases at 400 symbols/s for the weak-signal part of the stream.** Raised cosine over 3 symbols, 20 samples a
symbol: `KINDS["2rc3"] = (2, 20, 10, lambda t: np.where(abs(t) < 1.5, 1 + np.cos(2 * np.pi * t / 3), 0), 3)`. 469-481 Hz
by density, 403-406 Hz by total power, constant power, 16 histories instead of 512. No receiver change needed:
`limit/calc/two.py:two_rc` runs it on the shared bench (the known run has to be given as 0s and 1s).

| SNR in 3 kHz | -18 | -15 | -12 | -9 | -6 | -3 |
|---|---|---|---|---|---|---|
| as a whole, against today | 0% | -1% | -2% | -6% | -13% | -24% |
| one bit at a time, against today's | +36% | +35% | +29% | +18% | +1% | -17% |
| measured, white noise, 16 trials (airtime: 2 phases / 8 phases, s) |  | +13% (13.94 / 15.76) | +12% (7.59 / 8.46) | +3% (4.93 / 5.06) | -8% (3.67 / 3.40) |  |
| measured, quiet fading (0.5 ms, 0.1 Hz), 24 trials |  |  | +8% (11.75 / 12.70) |  |  |  |
| measured, moderate fading (1 ms, 0.5 Hz), 24 trials |  |  | +14% (9.89 / 11.23) |  | -6% (4.85 / 4.58) |  |
| measured, disturbed fading (2 ms, 1 Hz), 24 trials |  |  | +20% (10.05 / 12.01) |  |  |  |
| measured, the project's measured paths, 24 trials |  |  | +16% (9.62 / 11.11) |  | -4% (4.58 / 4.39) |  |

Measured = `limit/bench.py`, seed0 2000, the same trials for both, paired standard error 1-3 points; the 8-phase
reference is `8hs2-patient` (give-up rule off, as for the 2 phases) except white noise at -9 and -6 dB, where only
`8hs2` was on file. Delivered at -15 dB: 73 bit/s, 59% of Shannon, against 64 (51%).
So: 8 phases first, 2 phases for whoever is still listening (idea 1 of CONTEXT, with 2 rather than 4 as the thin end);
crossover with today's receiver near -8 dB. Against today's receiver as shipped (give-up rule on) the gain at -12 dB
is larger: +13% white, +25% quiet, +19% moderate, +39% disturbed, +18% measured paths.
Variants measured (white noise, 16 trials): raised cosine over 5 symbols at 500 symbols/s (16 samples, 64 histories)
holds on further up, +1 / +8 / +11 / +3% at -15 / -12 / -9 / -6 dB (15.53 / 7.85 / 4.55 / 3.31 s), but it is 500-508 Hz wide,
over the line at fine resolution; at 18 samples (444 symbols/s, 445-452 Hz) the advantage is gone (+3 / +3 / -5% at
-12 / -9 / -6 dB). Today's half-sine pulse at 20 samples reads the same as the 3-symbol one on paper and measured 2-4
points better (13.44 / 7.40 / 4.86 s) but its skirt lobe sits ON the 26 dB line (500 Hz at coarse resolution, up to
692 Hz at fine): not safe to rely on. So inside the width rule the 2-phase gain is confined to below about -8 dB.

**2. Today's 8 phases, faster, through a short filter, for the strong-signal start of the stream.** 22 samples a
symbol (364/s), then a 2-symbol Hamming low-pass (cut-off 0.45 symbol rates): ripple 0.80 dB, widths 500 / 399 Hz. As a
whole against today: -16 / -14 / -11 / -7 / 0 / **+7 / +11 / +16 / +25 / +33%** at -18 .. +9 dB. One bit at a time it only wins
from 0 dB (+2 / +7 / +18% at 0 / +3 / +6). The exact search grows to 32768 histories; whether a smaller search keeps the
gain is not settled. The 4-phase version (368/s, ripple 0.76 dB, 1024 histories) is the cheap half: +2 / +7 / +6% as a
whole at -6 / -3 / 0 dB, and one bit at a time +2 to +8% at every strength up to +3 dB.

**3. Sixteen phases at today's rate and pulse, only if listeners above +3 dB matter.** Same width, 4096 histories: as a
whole +1 / +3 / +11 / +24 / +32% at 0 / +3 / +6 / +9 / +12 dB, nothing below. One bit at a time it is 5-7% WORSE than today
below +3 dB, so it needs a reading better than one-pass binary.

**4. Linear rings, only for +3 dB and up and only with a new receiver.** 16 points (4 + 12) at +3 to +6 dB, 32 points
(4 + 12 + 16) above; root-raised-cosine roll-off 0.35, 376 symbols/s; peak over mean 4.9-5.7 dB. +27 / +52 / +86 / +127%
at +3 / +6 / +9 / +12 dB (the last at roll-off 0.1). Loses 6-65% below 0 dB. A different modem, not a variant of this one.

**5. Larger phase step, only for a receiver that reads the signal as a whole.** 4 phases, step 3/8 instead of 1/4,
Gaussian x3, 244 symbols/s, the same 512 histories as today: as a whole +2 / +4 / +6 / +8 / +3% at -18 .. -6 dB (94% of
Shannon at -15 dB, 81% at -9). One bit at a time it gives almost nothing (5 / 18 / 53 bit/s at -18 / -15 / -12 dB) because
no symbol lands on a fixed set of phases. Worth it only together with idea 2 of CONTEXT (a code that works with the
search).

Marginal: **4 phases in the middle** (Gaussian BT 0.3 over 3 symbols, 310 symbols/s, 256 histories). One bit at a time
+18 / +17 / +15 / +13 / +9 / +4% against today's at -18 .. -3 dB, but 2 phases beat it below about -6 dB, so it leads only
between -6 and -2 dB and by under 10%. CONTEXT's earlier real test of 4 phases gave +7% at -15 dB (6 trials).

## Not worth it

- **Longer, smoother pulses at the usual step** (8 phases raised cosine x4 at 363/s; 4 phases x6 at 470/s): as a whole
  the same as today below 0 dB (+1-2%, inside the noise), +5% at +3, +14% at +6; one bit at a time 14-16% WORSE than
  today from -18 to -3 dB; 32 to 64 times the search.
- **One-symbol pulses** of any kind: the skirts force 110-250 symbols/s; 3-20% under today from -12 dB up.
- **Linear shapes below 0 dB**: the peak-to-mean ratio is lost power. Best is offset 4-phase, roll-off 0.75 (2.2 dB):
  75 against 114 bit/s at -15 dB, 371 against 425 at -6.
- **Half the usual step at 450-530 symbols/s** (8 or 16 phases): the best constant-power shapes above +6 dB (1280
  bit/s at +12) but 23-30% under linear rings there, and 4-11% under today up to -3 dB; hopeless one bit at a time.
- **A 1-symbol filter**: 0.3 dB ripple, 302 symbols/s, +2-5% from -6 to 0 dB (screening figures). **A 3-symbol
  filter**: +10% at -3 dB for 4 phases but 1.1-1.9 dB of ripple and -19 to -31% at -15 dB.
- **Filtering the 2-phase signal**: loses 0.6 dB of power for 8% more symbols; worse than unfiltered below -6 dB.
- **4 phases at today's rate, as a whole**: equal to 8 phases up to -9 dB, then behind (-3% at -6, -7% at -3).

## References

- **Shannon, CONTEXT's figure**: 500 log2(1 + 6 snr), mean power = peak. An upper bound for a signal strictly inside
  500 Hz; the 26 dB rule lets 0.25% of the power fall outside, which is not enough to matter.
- **Peak-limited reference** (`peakcap.py`): the capacity of a channel whose input is limited in peak, not mean, one
  complex sample at a time (Shamai and Bar-David 1995, after Smith 1971), at 500 samples/s, computed here by
  Blahut-Arimoto over ring radii. It bounds any signal strictly inside 500 Hz whose envelope stays under the peak,
  because its Nyquist samples obey the same limit. It equals Shannon to 1% up to -9 dB, is 96% of it at -6 dB, 91% at
  -3 dB, 87% at 0 dB and 83-84% from +3 dB up. Up to -3 dB the best input is ONE ring: constant power is the right kind
  of signal for weak signals, and rings inside it appear only from 0 dB. So "percent of Shannon" overstates the
  reachable gap by about a sixth above 0 dB and hardly at all below -6 dB.
- **What I do not have**: the true capacity of a continuous-time signal under a peak-envelope limit AND the 26 dB width
  rule. The sample-wise bound ignores that a band-limited signal overshoots between its samples; the true figure is
  lower, by an amount I cannot give. Only the two references above.

## Method and checks

- One engine (`engine.py`): a forward-backward sum over every history of any signal of the form "known rotation x
  phase state x waveform of the last K symbols", 16 samples a symbol, symbol rate free. A filter's memory is carried
  exactly (K grows by the filter's length). Linear shapes with a root-raised-cosine filter have no memory, so their
  rates are the standard constellation ones at mean power = peak / (peak over mean), by Gauss-Hermite integration.
- Reproduces today's signal (`check.py`, and the first row above): 113.5 / 194.5 / 304.2 / 425.1 / 537.3 bit/s at -15 ..
  -3 dB against CONTEXT's 114 / 196 / 306 / 427 / 539; one bit at a time 0.312 / 0.549 / 0.907 / 1.371 / 1.845 bits a symbol
  against 0.313 / 0.552 / 0.916 / 1.383 / 1.856; widths 496 / 380-383 Hz against 497 / 382. Mine run about 1% low
  throughout, inside the scatter of the earlier 40000-symbol runs.
- Every rate saturates at log2(phases) x symbol rate at high SNR (3.000 and 2.000 bits a symbol at +30 dB).
- Screening: 348 constant-power shapes and 88 filtered ones at 2500-6000 symbols (data seed 0). Reported figures:
  fresh data and noise (seed 11), longer runs. The best of 346 noisy figures flattered the winners by 3-5% at weak
  signal; the fresh runs removed that (one shape fell from 65 / 120 / 207 to 62 / 114 / 197).
- Width: `widths` in `engine.py` is `limit/scratch/widths4.py`'s rule (the same as `explore/compare.py:shape`, about the
  centroid, 2-3 Hz resolution). For every constant-power and filtered shape the density reading is the wider one.
  `width_check.py` repeats it on the project's own generator at 8 kHz for the shapes proposed.
- Linear shapes: peak is the highest sample of 200000 symbols; the level passed 1 time in 10000 is 0.2-1.2 dB lower.

## Not settled

- Whether the receiver can read today's 8 phases as a whole at weak signal. If it can, 2 phases buy nothing below -12
  dB (the two carry the same as a whole); the measured +13% says today's receiver cannot. The two routes compete for
  the same loss.
- The 2-phase measurements: 16 trials in white noise at four strengths, 24 on each fading channel at -12 dB (two of
  them also at -6 dB); nothing at -15 dB on fading. Known symbols were left at 5 in 40 (shorter in time at 400
  symbols/s). How to splice two alphabets into one stream, and where to switch, was not tried.
- The best 2-phase pulse between -9 and -6 dB: on paper 5- and 6-symbol pulses at 500-540 symbols/s lead there, but
  the one measured only won while sitting on the width line.
- The filtered shapes with a search smaller than exact; and any filter other than a Hamming-windowed low-pass.
- One-bit-at-a-time figures use Gray labels on the tone or on the phase reached. Other labels were not tried.
- The true worst-case peak of the linear shapes, and what clipping the rare peaks would return.
- Differences under 1% between constant-power shapes below -9 dB are inside the noise of these runs.

## Files (all in `limit/calc/`)

`engine.py` engine; `check.py` reproduction of CONTEXT; `sweep.py`, `sweep2.py`, `sweep3.py` -> `cpm_sweep.jsonl`
(constant power); `filt.py`, `filt2.py`, `filt3.py` -> `filt.jsonl` (filtered); `linear.py` -> `linear.json`;
`peakcap.py` -> `peakcap.json`; `final.py` -> `final.jsonl` (fresh seeds); `tables.py` -> the tables above; `report.py`
ranks the screening files; `width_check.py`, `width_check2.py`; `two.py` bench factories, `bench_two.jsonl` their runs.
Run any of them as `cd limit/calc && uv run --with numba --with numpy --with scipy python NAME.py`.

## TL;DR

- Below -9 dB all constant-power shapes carry the same; switch the weak-signal part of the stream to 2 phases at 400
  symbols/s (raised cosine x3): +35% on paper for a one-pass binary read at -15 dB, +13% measured with today's
  receiver untouched, +8 to +20% on the four fading channels at -12 dB; it loses above about -8 dB.
- From -6 to 0 dB today's shape is within 7-16% of the best found; a short filter at a faster symbol rate gives
  +7-11% at -3 to 0 dB as a whole; nothing found gets past 69 / 59 / 53% of Shannon at -6 / -3 / 0 dB.
- From +3 dB linear rings win by 27% to 2.3x, but that is another modem; within this one, 16 phases add 3-32% there.
- The peak limit itself costs under 10% up to -3 dB and about a sixth above 0 dB (Shamai-Bar-David reference).
- Not settled: whether an as-a-whole reading of 8 phases would make 2 phases unnecessary; filtered shapes with a
  practical search; 2 phases on the quiet and disturbed channels.
