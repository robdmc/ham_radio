# Trials diary, 28-29 December 2026 (unedited)

The log kept while the trials in `shannon-trials.md` ran, copied whole from `limit/TRIALS.md` on branch `experiments/shannon-limit`, commit `9befb8c`. Start with that page: this one is in order of time, and later entries correct earlier ones. Paths beginning `limit/` are on that branch. Tracks: `calc` and `splice` (signal shape), `code` and `nonbin` (the code), `iterate` and `budget` (the receiver), `bench`, `final` (putting it together), `referee` (checks), `orchestrator` (decisions). `final` changed meaning at 01:57 and again at 03:22.

---

# Trials: pushing the 8-tone modem toward the Shannon limit

Branch `shannon-limit`, started 2026-12-28 22:00 EST. Append-only log of every trial, kept apart from dnote
(dnote is read-only for this work). Newest entries at the bottom. One entry per trial:

    ## HH:MM  track  short title
    what was tried, the command that reproduces it, the numbers, the verdict (win / loss / inconclusive), what it suggests next

Rules for everyone writing here: append with a single `cat >> limit/TRIALS.md <<'EOF'` per entry; never rewrite
or reorder the file; quote the SNR in 3 kHz; quote both 26 dB width readings when the signal's shape changes.

## 22:10  orchestrator  constraints as set by the owner
Peak envelope power is the transmitter limit (added by the owner at the start): shapes whose power varies are
allowed but are judged at equal peak power. Width stays at 500 Hz by the 26 dB rule. Shared brief: `limit/CONTEXT.md`.
Earlier scratch scripts (white-noise runner, bit-at-a-time rates, phase-wrap) copied to `limit/scratch/`.

## 22:19  code  how honest the beliefs are, pass by pass (white noise, 12 signals, 15 s heard at -15 dB, 3 s at -6 dB)
`limit/code/calib.py -15 15 12` and `-6 3.0 12`: the soft bits going into the decoder, after the `honest=.5` scaling, are right to within about
10% (best further factor 0.88-1.04) and perfect scaling would add under 2% of information. So the scaling itself has nothing left to give.
But what comes OUT of the turbo decoder on unread signals claims far too much: at -15 dB the message bits truly carry 0.35 of the message where 0.66
is claimed (pass 5), and at -6 dB the true figure falls with more passes (0.48 at pass 1, 0.41 at pass 5) while the claim rises. Suggests damping what is fed
back (inside the turbo loop, between passes, or both). Next: measure airtime with damping.


## 22:15  calc  engine for the information rate of any finite-state signal, checked against CONTEXT.md
`limit/calc/engine.py`: one forward-backward sum (numba) for any signal of the form "known rotation x phase state x waveform of
the last K symbols": constant-power shapes of any pulse, length and index, the same through a short filter, linear signals
with memory. Readings: as a whole, one symbol at a time, one bit at a time (Gray), each labelling either the tone or the
phase reached. Peak power 1, SNR in 3 kHz against the peak, 16 samples a symbol, symbol rate free (not tied to 8 kHz).
Check (`cd limit/calc && uv run --with numba --with numpy --with scipy python check.py`, 2 x 20000 symbols): 8 phases at
266.67 symbols/s: widths 496 / 383 / 312 Hz (CONTEXT 497 / 382 / 309); whole 0.424 / 0.727 / 1.139 / 1.591 / 2.014 / 2.410
bits a symbol at -15 .. 0 dB (CONTEXT 0.429 / 0.735 / 1.149 / 1.602 / 2.022 / 2.416); bits by phase 0.312 / 0.548 / 0.904 /
1.363 / 1.841 / 2.280 (CONTEXT 0.313 / 0.552 / 0.916 / 1.383 / 1.856 / 2.288). 4 phases: 483 / 367 / 300 Hz; whole 0.423 at
-15 (0.426). Saturates at exactly 3.000 and 2.000 at +12 and +30 dB. Verdict: reproduces, about 1% below CONTEXT throughout,
within the noise of the earlier 40000-symbol runs (mine regress out the noise's known-mean part of the true path's score,
which cuts the scatter at weak signal several-fold). Side finding: labelling the TONE instead of the phase reached is
ruinous for a one-pass reading (8 phases, -15 dB: 0.063 bits a symbol against 0.312), as expected for a differential signal.
A first sweep without that regression (6000-8000 symbols) scattered +-5% at -18 dB (one shape read above Shannon); kept as
`cpm_sweep_first_noisy.jsonl`, superseded.
## 22:22  code  the give-up rule replayed on recorded passes (12 signals each at -15 and -12 dB, seeds 1000-1011, code unchanged)
`trace.py` records every pass of every try without a rule; `replay.py`, `search_rules.py` replay any rule, step and pass limit on the same signals.
Against rule off, 5% steps, 10 passes: today's rule costs +0.71 s of 15.81 at -15 dB (+4.5%; 8 longer, 0 shorter) and +0.22 s of 8.48 at -12 dB (+2.6%; 7, 0),
a floor since tries stop 7.5% after the first read; it does 0.59 and 0.65 of the work. So about half of the 10% first believed.
Why it misfires: it demands 0.75 of the message and a scale above 0.35 at the FIRST look, before the decoder has helped; tries that succeed began as low as 0.52 and 0.30.
2.5% steps instead of 5%: -1.8% / -1.3% airtime for 1.85x work. 16 passes instead of 10: -2.2% / -1.5% for 1.2-1.3x work. Both: -3.6% / -2.9% for 2.2-2.4x work.
A rule that looks at the third pass (at least 0.85 heard), the fifth (1.0) and then for standstill over 3 passes: +0.5% airtime at 0.6-0.75 of the work (tuned on these signals; check on fresh ones).

## 22:22  code  the codes alone, one-bit symbols in white noise (`limit/code/bpsk.py`)
Share of the limit reached, at Es/N0 -9 dB (60 trials, rate about 0.14) and -11 dB (40 trials, rate about 0.09): today 0.838, 0.812; third to fifth generators
per encoder: rate 1/7 0.879, -; 1/9 0.883, 0.851; 1/11 0.883, 0.864. Theory for a perfect 1/5 code repeated: 3% and 7% lost; so nearly all of it comes back.
Losses: a third encoder with its own shuffle 0.799 (1/7), 0.813 (1/10); 16-state encoders at -11 dB 0.798 (1/5).

## 22:22  code  carrying beliefs from one try to the next instead of starting afresh (loss)
(The two code entries above stamped 22:22 were written about 22:17.) `onward.py -12 5.5 1.025 1000:1012 now PASSES FRESH`: at -12 dB, 2.5% steps, 12 signals:
starting afresh each try 8.36 s; carrying on with 2 passes per try 8.76 s, 3 passes 8.72 s, 3 passes and a fresh start every sixth try 8.61 s. The receiver locks into its own
mistakes. Loss; starting afresh is worth its price.

## 22:22  code  damping what is fed back (loss at -6 dB, 16 paired signals, 10 passes, 2.5% steps)
`trace.py ... damp=.75`: +0.6% airtime (0 shorter, 3 longer); `back=.7`: +0.9% (0 shorter, 5 longer). Overclaiming is a symptom of tries that fail, not their cause, at this strength.


## 22:21  calc  reference: capacity under a peak limit (not a mean limit)
`limit/calc/peakcap.py` (Blahut-Arimoto over ring radii; Shamai & Bar-David's peak-limited channel, one complex sample at a
time, 500 samples/s; it bounds any signal strictly inside 500 Hz whose envelope stays under the peak, since its Nyquist
samples obey the same limit). bit/s at -18 .. +12 dB in 3 dB steps: 66 / 125 / 231 / 401 / 638 / 911 / 1216 / 1556 / 1930 /
2332 / 2758, against Shannon with mean = peak 66 / 125 / 232 / 406 / 663 / 1001 / 1404 / 1849 / 2319 / 2802 / 3293.
Up to -3 dB the best input is ONE ring (constant power); from 0 dB up, inner rings appear and the peak limit costs 13-17%.
Verdict: below about -3 dB the peak limit itself costs under 10%; constant power is the right kind of signal there, and
the CONTEXT Shannon figure is a fair yardstick. Above 0 dB "percent of Shannon" overstates the gap by about a sixth.

## 22:22  calc  linear shapes at equal PEAK power (root-raised-cosine filter)
`uv run --with numba --with numpy --with scipy python linear.py` -> `linear.json`, `linear.log`. 2/4/8/16 phases, 16 and 32
rings, 16 and 64 square, offset and pi/4 four-phase; roll-off 0.1-1.0; 200000 symbols each for peak and width; symbol rate
set so the wider 26 dB reading is 500 Hz; rates are the standard ones at mean power = peak / (peak over mean).
Peak over mean (whole run): 4 phases 6.7 dB at roll-off 0.1, 4.0 at 0.35, 3.4 at 0.5; offset 2.2 dB at 0.75; pi/4 3.3 dB at
0.35; 8 phases 3.9 dB at 0.35; 16 rings 4.9 dB at 0.35; 64 square 7-8 dB. Width by density is (1 + 0.94 x roll-off) symbol
rates, so 376 symbols/s at roll-off 0.35.
Best linear bit/s at -18 .. +12 dB: 40 / 76 / 138 / 238 / 371 / 525 / 710 / 935 / 1201 / 1487 / 1818 (offset 4-phase up to -6;
pi/4 4-phase at -3; 8 phases at 0; 16 rings at +3, +6; 32 rings at +9, +12). Today's 8hs2 from the same engine:
62 / 114 / 195 / 305 / 425 / 538 / 644 / 741 / 797 / 806 / 807.
Verdict: LOSS below 0 dB (the peak-to-mean ratio costs 35-40% at -15 dB), WIN from +3 dB up (+26% at +3, +51% at +6, 2.3x at
+12). Crossover at about 0 dB.

## 22:25  iterate  the search's transfer curve, and why the "flat turbo code" explanation is wrong on the model
Model (`limit/iterate/model.py`): 8-phase signal, known steady channel, white noise, all 30 samples a symbol, no known symbols; a forward-backward
pass over the 64 states that takes priors on the bits and returns what the signal adds. `cd limit/iterate && uv run --with numba --with numpy --with scipy python exit1.py -15 20000`.
Transfer curve at -15 dB, information per bit out for information per bit fed in as priors (0, .1, .. 1):
- bits name the phase reached, Gray (today): 0.104 .11 .118 .125 .133 .141 .149 .157 .167 .177 0.188. Nearly a straight line. Area 0.139-0.142
  (erasure / Gaussian priors, 11 points) against whole/3 = 0.143: the area rule holds.
- phase, counting order: 0.055 -> 0.245; phase, labels chosen so neighbours differ in 2-3 bits ("anti", "ssp"): 0.013 -> 0.32. Steeper, same area.
- bits name the phase STEP (the tone), Gray: 0.022 .029 .038 .047 .059 .082 .106 .154 .225 .367 1.0. Starts five times lower, ends at certainty (the
  signal is then a recursive code). Same area.
The turbo code's own curve (`exit2.py -15 3173`), at 0.110 message bit per sent bit (0.330 a symbol, ABOVE the one-pass 0.104): fed 0.10 a sent bit it returns
0.14 about each sent bit, fed 0.12 -> 0.29, 0.14 -> 0.56, 0.16 -> 0.90, 0.18 -> 1.0. It is not a step: it climbs over 0.09-0.17, about the search's own
range (0.104-0.188), so the two curves leave a tunnel open at 0.33 bit a symbol and the loop should gain. The premise in the brief (a strong code has a flat curve,
so looping cannot pass the one-pass figure) does not hold for this 1048-bit, 8-state code with its repeats.
Verdict: the theory says today's code and labels CAN loop well past one pass. See the next entry for what the loop does on the model.

## 22:27  iterate  today's turbo code on the model: the loop gains 21-31%, and passes the one-pass limit
`limit/iterate/sim.py SNR 24 5 turbo1|turboL gray quiet` (see `batchA.sh`). 1048 message bits, 24 messages a point (seed 5, not used for tuning), decoding tried on
prefixes growing 4% a step. turbo1 = one pass of the search then 12 decoder rounds; turboL = looped exactly as the receiver does (10 x (search with priors, 3 rounds)).
Bits per data symbol (percent of the whole-signal figure):
| SNR | whole | one-pass limit | turbo one pass | turbo looped |
| -15 | 0.429 | 0.313 | 0.251 (59%) | 0.330 (77%) |
| -12 | 0.735 | 0.552 | 0.454 (62%) | 0.580 (79%) |
| -9 | 1.149 | 0.916 | 0.798 (69%) | 0.966 (84%) |
| 0 | 2.416 | 2.288 | 2.089 (86%) | 2.244 (93%) |
The real receiver, same units (CONTEXT airtimes, 10 trials): 0.256 / 0.498 / 0.861 at -15 / -12 / -9 dB, i.e. 78% / 86% / 89% of what the SAME code and loop
reach on the model, and close to the model's ONE-pass turbo. Verdict: the loss is not in the code's shape; it is between the model and the receiver (path
knowledge, the 3-samples-a-symbol front end, the scaling, the give-up rule). Probing that next with the receiver's own code (`probe.py`).
Other labels with the looped turbo code at -15 dB (24 messages): counting order 0.251, "msp" 0.232: both lose to Gray (0.330). A steeper curve that starts
lower does not help a code that needs 0.09 a bit before it returns anything. Loss.

## 22:45  iterate  step-named signal + unequal repetition on the model: +7% at -15 dB over the looped turbo code, a tie at -12, a loss at -9
Bits name the phase STEP, so the signal is a recursive inner code (a bit is certain once all others are known); outer code = each message bit just repeated, some
bits more often than others, shares fitted to the search's curve by linear programming (`limit/iterate/fit.py -15,-12,-9`); decoder = search <-> sum of a bit's other
copies, up to 150 rounds. The fit promises 0.404 / 0.66 / 1.0 bit a symbol at -15 / -12 / -9 dB (94 / 90 / 87% of whole) for endless length.
`limit/iterate/sim.py SNR 24 5 rep gray|natural d:share,...` (`batchB.sh`), 1048 bits, 24 messages a point, seed 5 (fresh), bit/data symbol:
| SNR | turbo looped | repetition, shares fitted at that SNR | plain equal repetition | the -15 dB shares heard at this SNR |
| -15 | 0.330 | 0.353 (Gray steps), 0.347 (counting) | 0.298 | 0.353 |
| -12 | 0.580 | 0.564 (Gray), 0.585 (counting) | 0.604 | 0.413 |
| -9 | 0.966 | 0.938 (Gray), 0.926 (counting) | (see later entry) | 0.429 |
Verdict: a small win at -15 dB only (82% of whole against 77%), at 2-3 times the decoder work, and the airtime scatters more (sd 207 symbols against 124).
One fixed set of weights does not serve all strengths: the -15 dB weights lose 30-55% at -12 / -9 dB because the lightly repeated bits arrive too late. An endless
stream would have to send every bit about three times first and only then favour the heavy ones. Not worth carrying to the receiver on this evidence.

## 22:47  iterate  looped turbo code on the model: schedule, damping, an over-claiming search (all within 2%)
`batchC.sh`, -15 dB, 24 messages: 10 x 3 rounds (as built) 0.330; 20 x 2: 0.334; 30 x 1: 0.333; 20 x 3: 0.333; feedback scaled by 0.8: 0.327; search given likelihoods
raised to the power 1.4 and its soft bits scaled back by 1/1.4 (what the receiver's 3-samples-a-symbol front end plus `honest` amounts to): 0.323.
Verdict: with the path known the loop is saturated at about 0.33; none of these matters. Inconclusive as improvements, useful as a floor under the next entry.

## 22:50  iterate  the real receiver's loop: it is the path fit that stops it (genie test), not the code
`limit/iterate/probe.py -12 5.5 10 built free:thrifty=0 genie:thrifty=0,genie=1 genie_nohonest:thrifty=0,genie=1,honest=0`: the receiver's own code (subclass of
`explore/cpm.py:Cpm`, nothing outside limit/ changed), white noise, steady channel, 128 bytes, 10 signals, the same noise for every variant. "genie" = the path
fit, noise estimate and echo removal are given the TRUE symbols; the search and the decoder are not.
| -12 dB | airtime | bit/data symbol |
| as built | 9.04 s | 0.498 |
| give-up rule off | 8.94 s | 0.503 |
| true-symbol path | 7.73 s | 0.582 (the model's looped figure is 0.580) |
| true-symbol path, `honest` off | 8.36 s | 0.538 |
So with the path known the receiver equals the model, and the whole 14% lies in the path fit. `honest` settles at 0.72 even then: the front end filters to
+-285 Hz and keeps 3 samples a symbol, so neighbouring noise samples are alike and likelihoods come out about 1.4 x too sharp; the scaling is needed and works.
Pass by pass at 7.8 s heard (`limit/iterate/trace.py -12 7.8 10`), true information per sent bit (measured against the sent bits), code rate 0.192 a sent bit:
| pass | 0 | 1 | 2 | 3 | 5 | 7 | 9 | read |
| as built, search -> decoder | 0.136 | 0.153 | 0.159 | 0.162 | 0.165 | 0.166 | 0.162 | 0 of 10 |
| as built, decoder -> search (claimed) | 0.019 (0.088) | 0.055 (0.094) | 0.062 (0.118) | 0.064 (0.145) | 0.056 (0.206) | -0.004 (0.275) | -0.034 (0.297) | |
| true-symbol path, search -> decoder | 0.188 | 0.203 | 0.217 | 0.228 | 0.229 | 0.232 | 0.232 | 7 of 10 |
| true-symbol path, decoder -> search (claimed) | 0.155 (0.175) | 0.281 (0.288) | 0.512 (0.508) | 0.668 (0.681) | 0.677 (0.690) | 0.744 (0.749) | 0.745 (0.743) | |
Reading: the first soft bits hold 28% less than with the true path (0.136 against 0.188, which is the model's one-pass 0.184). The code is then fed 71% of its rate,
returns a few hundredths of a bit while claiming several times that, the over-claimed beliefs go back into the path and noise refit (beliefs that include the
symbol's own sample), and by pass 7 the feedback is worse than none. With the true path every claim equals the truth and the loop climbs.
Telling the fit the path is nearly steady (`stiff=.2`, `.02`: fading rates x 0.2, x 0.02) lifts the first pass to 0.159 / 0.167, but the loop still stalls (1 and 0 of 10).
Verdict: this is why today's loop gains nothing. Next: loop fixes in the copy.

## 22:34  calc  constant-power family swept: 346 shapes, each at exactly 500 Hz
`limit/calc/sweep.py`, `sweep2.py`, `sweep3.py` -> `cpm_sweep.jsonl` (2500-6000 symbols each, data seed 0; screening only).
2, 4, 8, 16 phases; index from half to three times the usual 1/phases; rectangular, half-sine, raised-cosine and Gaussian
pulses 1 to 7 symbols long; symbol rate set so the wider of the two 26 dB readings is 500 Hz (the density reading always
binds for these). What the screening showed, confirmed or corrected by the long fresh-seed runs of the next entry:
- 1-symbol pulses lose everywhere (skirts force 110-250 symbols/s).
- Longer smoother pulses at the usual index raise the symbol rate inside 500 Hz (8 phases: 269/s with half sine x2,
  363/s with raised cosine x4, 410/s x5; 4 phases 273 -> 470/s x6; 2 phases 400 -> 542/s x6) and win from +3 dB up.
- A larger index (1.5x) with a 3-4 symbol Gaussian pulse fills the 500 Hz more evenly and wins by 4-8% at -15 .. -9 dB.
- A smaller index (half) with 8 or 16 phases at 450-530 symbols/s is the best constant-power shape at +6 dB and above
  (1280 bit/s at +12 dB) and loses 5-10% below -3 dB.
Lesson (a loss for the method): picking the best of 346 noisy screening figures flatters the winner by 3-5% at weak signal;
the 6-symbol 4-phase shape read 65 / 120 / 207 at -18 / -15 / -12 dB in screening and 62 / 114 / 197 on fresh data.

## 22:35  calc  constant power through a short filter: small ripple, faster symbols
`limit/calc/filt.py`, `filt2.py` -> `filt.jsonl` (73 shapes). Hamming-windowed low-pass of 1, 2 or 3 symbols after the
constant-power signal; peak set back to 1 (ripple paid in full); the filter's memory carried exactly in the forward sum.
Today's shape at 359 symbols/s through a 2-symbol filter (cut-off 0.45 symbol rates): peak over mean 0.80 dB, widths
500 / 399 Hz. Fresh seeds, 8000 symbols: 52 / 98 / 173 / 284 / 425 / 574 / 715 / 855 / 987 / 1063 / 1078 bit/s at -18 .. +12 dB
against today's 62 / 114 / 195 / 304 / 425 / 537 / 643 / 738 / 791 / 800 / 800. Verdict: WIN from -3 dB up (+7% at -3, +11% at 0,
+16% at +3, +25% at +6), LOSS below -6 dB (-14% at -15: the ripple is lost power and the faster symbols buy nothing there).
A 1-symbol filter does almost nothing (0.3 dB ripple, 302 symbols/s); a 3-symbol filter goes further at +3 dB and above
but costs 1.4-1.9 dB of peak.
## 22:33  code  real parity instead of repeats below rate 1/5, in the real receiver (no gain at -15 dB, loss at -18 dB)
Variant `g11` of `limit/code/lowcode.py` (five generators per encoder, rate 1/11, first 5k sent bits unchanged), paired seeds, no give-up rule.
-15 dB (12 pairs, 2.5% steps, seeds 1000-1011, now15/g15.jsonl): 14.97 against 15.17 s with 16 passes (-1.3% +-1.6; 6 shorter, 4 longer), 15.68 against 15.78 with 10 (-0.6% +-1.7; 6, 5).
-18 dB (10 pairs, 5% steps, seeds 2000-2009, x18.jsonl): 33.09 against 31.56 s with 16 passes (+4.9% +-2.3; 2 shorter, 6 longer), 34.25 against 32.16 with 10 (+6.5%; 1, 8).
The codes alone gain 5-6% (bpsk.py), but the receiver loops, and repeats give the loop help from the first pass where new parity gives none until the code is nearly
solved. Below -15 dB repeats are the better partner. Strong signals are unchanged by construction (bits past 5k are only reached below about -11 dB).

## 22:33  code  where the three bits of a symbol get their information (perbit.py, known channel)
Alone, Gray labels: 0.147 / 0.151 / 0.015 bit at -15 dB of 0.429 in all; 0.394 / 0.402 / 0.119 of 1.149 at -9; 0.819 / 0.823 / 0.646 of 2.416 at 0 dB. The third bit is almost
unreadable until the other two are known, and then carries about 30% of everything, at every strength from -15 to 0 dB. So: a separate small code (30% of the message)
on the third bit, read after the rest (`split.py`). Being measured.

## 22:36  code  a separate small code on the third bit of each symbol (loss; stopped early)
`split:.3:2:g11` (split.py), no give-up rule, 16 passes: -15 dB 5% steps, first 5 seeds: 17.35 s against 15.6 s for today's code (4 of 5 longer); -12 dB, first signal 10.03 against 8.23.
Stopped there: 5 pairs, but far off. Reason: it needs the first two bits read in one pass, and at the first look the receiver has only about two thirds of the information a
known path would give (0.138 per distinct bit at 15 s, calib.py, which is 0.07 per sent bit against 0.104). Today's code climbs out by looping; a split code cannot. Worth another look only if the path is known better.

## 22:36  code  parity in an evenly spread order (`nowe`), middle and strong signals (30 pairs each, 1.25% steps, seeds 2000-2029)
0 dB: 2.07 against 2.10 s, -1.1% +-0.5 (16 shorter, 7 longer). -3 dB: 2.57 against 2.55 s, +0.9% +-0.7 (9 shorter, 15 longer). Nothing to gain overall; the random order stays.

(Correction to the split-code entry just above: before stopping it had 6 signals at -15 dB, mean 17.7 s against 15.9 for today's code on the same seeds and 5% steps, and 4 at -12 dB: 10.0, 9.5, 11.6, 8.9 s against 8.1 on average.)


## 22:41  calc  serious candidates on fresh seeds; today's signal reproduced; best-of-many flattery removed
`cd limit/calc && uv run --with numba --with numpy --with scipy python final.py <names>` -> `final.jsonl`, `final.log`,
`final2.log` (data and noise seed 11; 100000 symbols for small searches, 30000 or 8000 for large; standard errors in the log).
Today's 8hs2 at 266.67 symbols/s, 100000 symbols: as a whole 62.2 / 113.5 / 194.5 / 304.2 / 425.1 / 537.3 / 642.8 / 738.2 /
791.0 / 799.8 / 800.0 bit/s at -18 .. +12 dB (standard error 0.2-0.8); one bit at a time 45 / 83 / 146 / 242 / 366 / 492 /
608 / 716 / 787 / 800 / 800. CONTEXT's 114 / 196 / 306 / 427 / 539 at -15 .. -3 dB reproduced to 1%.
As a whole, against today (same order, -18 .. +12 dB):
- 2 phases, half sine x2, 400/s: 62 / 112 / 188 / 281 / 360 / 395 / 400 ...; one bit at a time THE SAME (62 / 112 / 188 / 281).
- 2 phases, raised cosine x3, 415/s: 62 / 113 / 190 / 286 / 370 / 409 / 415; bits the same to 1%.
- 4 phases, Gaussian x3, 310/s: 63 / 115 / 198 / 311 / 433 / 534 / 599 / 620; bits 54 / 97 / 169 / 274 / 399 / 512.
- 8 phases, raised cosine x4, 363/s: 62 / 114 / 196 / 308 / 431 / 547 / 658 / 775 / 898 / 1013 / 1078; bits 39 / 72 / 126 / 207 /
  310 / 415 (worse than today's).
- 4 phases, step 3/8, Gaussian x3, 244/s: 64 / 118 / 207 / 328 / 440 / 482 / 488; bits 5 / 18 / 53 / 143 (useless one pass).
- 8 phases, step 3/16, Gaussian x3, 232/s: 63 / 117 / 204 / 325 / 456 / 565 / 646 / 689.
- 16 phases, today's pulse and rate: 62 / 114 / 195 / 305 / 427 / 540 / 650 / 764 / 881 / 991 / 1055.
- 8 phases, half step, half sine x3, 533/s: 60 / 106 / 177 / 272 / 380 / 497 / 625 / 769 / 928 / 1100 / 1280.
Verdicts: as a whole, every constant-power shape carries the same below -9 dB to within 6% (WIN of 4-8% for the larger
step, only for a receiver that reads the whole); one bit at a time, 2 phases WIN by 35 / 29 / 18% at -15 / -12 / -9 dB;
longer pulses at the usual step are a LOSS for a one-pass binary reading.

## 22:42  calc  width caught on the line: 2 phases with today's pulse at 400 symbols/s
`uv run ... python width_check.py` and `width_check2.py` (the project's own generator, explore/cpm.py:wave, at 8 kHz).
2 phases, half sine x2, 20 samples a symbol: a skirt lobe at +-320 Hz sits at -26.1 dB against the mean density inside
(segment 1024 or 2048: width 500 Hz), -25.9 dB at segment 4096 (504 Hz in one run of 600000 symbols, 692 Hz in another of
300000). By total power 438-441 Hz. Verdict: it does NOT safely meet the rule; inconclusive by a tenth of a dB.
2 phases, raised cosine x3, 20 samples a symbol (400 symbols/s): 469-481 Hz by density, 403-406 Hz by total power, lobe
at -28.3 dB: safely inside. Use that one. (Also: 4 phases with today's pulse at 28 samples is 520 Hz; today's 8 phases
at 22 samples unfiltered is 676 Hz.)

## 22:43  bench  shared benchmark and the baseline of today's modem on HF channels
`limit/bench.py`, described in `limit/BASELINE.md`. 40 trials a cell, 128 bytes, seeds 2000-2039, constant power (peak/average 0 dB).
`uv run --with numba --with numpy --with scipy python limit/bench.py --modem 8hs2 --channel awgn,measured,quiet,moderate,disturbed --snr=-12,-6,0 --trials 40 --seed0 2000 --jobs 3`
| channel | SNR dB | read | airtime s (mean +- s.e.) | median s | bit/s | % white | % ergodic | % path |
|---|---|---|---|---|---|---|---|---|
| awgn | -15 | 40/40 | 17.65 +-0.66 | 16.77 | 58 | 46 | 46 | 46 |
| awgn | -12 | 40/40 | 8.86 +-0.11 | 8.89 | 116 | 50 | 50 | 50 |
| awgn | -9 | 40/40 | 5.14 +-0.03 | 5.20 | 199 | 49 | 49 | 49 |
| awgn | -6 | 40/40 | 3.42 +-0.02 | 3.35 | 300 | 45 | 45 | 45 |
| awgn | -3 | 40/40 | 2.60 +-0.02 | 2.63 | 394 | 39 | 39 | 39 |
| awgn | 0 | 40/40 | 2.13 +-0.01 | 2.16 | 481 | 34 | 34 | 34 |
| measured | -12 | 39/40 | 12.10 +-0.86 | 10.30 | 85 | 37 | 39 | 37 |
| measured | -6 | 40/40 | 4.46 +-0.24 | 3.98 | 230 | 35 | 39 | 38 |
| measured | 0 | 40/40 | 2.64 +-0.14 | 2.32 | 387 | 28 | 31 | 32 |
| quiet | -12 | 39/40 | 13.30 +-1.42 | 10.81 | 77 | 33 | 37 | 48 |
| quiet | -6 | 40/40 | 5.04 +-0.46 | 3.88 | 203 | 31 | 36 | 48 |
| quiet | 0 | 40/40 | 2.67 +-0.17 | 2.27 | 383 | 27 | 33 | 40 |
| moderate | -12 | 40/40 | 11.50 +-0.52 | 10.81 | 89 | 38 | 42 | 44 |
| moderate | -6 | 40/40 | 4.48 +-0.17 | 4.18 | 228 | 34 | 41 | 44 |
| moderate | 0 | 40/40 | 2.53 +-0.08 | 2.44 | 405 | 29 | 35 | 39 |
| disturbed | -12 | 40/40 | 13.77 +-0.70 | 13.14 | 74 | 32 | 35 | 36 |
| disturbed | -6 | 40/40 | 4.71 +-0.13 | 4.60 | 217 | 33 | 39 | 38 |
| disturbed | 0 | 40/40 | 2.53 +-0.05 | 2.50 | 404 | 29 | 35 | 36 |

An unread trial counts as 40 s. No wrong answers. "Ergodic" is the Shannon figure averaged over the fading; "path" is the limit's airtime on the very paths drawn over the airtime taken.
A first run of 8 trials a cell (seeds 1000-1007) was too noisy on fading: moderate -12 dB read 68 bit/s against 89 with 40.
Verdict: baseline. White noise agrees with CONTEXT.md (17.56 s reproduced exactly with its runner).

## 22:43  bench  give-up rule off, on all channels: never later, 10-12% less airtime in the weak cells it hurts
Same seeds, `--modem 8hs2-patient`, 40 trials. Mean airtime, rule on -> off: awgn -15 dB 17.65 -> 15.89 s (saves 1.76 +-0.60), awgn -12 8.86 -> 8.62;
at -12 dB quiet 13.30 -> 11.73 (1.57 +-0.66), disturbed 13.77 -> 12.10 (1.67 +-0.50), moderate 11.50 -> 11.13, measured 12.10 -> 11.91; about 1% at -6 dB.
No trial got later. Most of the gain is a few trials that otherwise run on to 20-40 s. Compute 1.3-1.9 times. Verdict: win for airtime; compare new receivers
that have no such rule against `8hs2-patient`, or the rule's loss will look like their gain.

## 22:43  bench  echo reach doubled to +-5 ms: small, mixed; not the cause of the worst real path
`--modem bench_checks.reach:wide` (nine path copies instead of five, the outer four subtracted using the decoder's beliefs), seeds 2000-2039. Airtime saved:
measured -12/-6/0 dB 0.22 +-0.12, 0.10 +-0.06, 0.08 +-0.05 s (2-3%); disturbed 0.37 +-0.62, -0.13 +-0.07, -0.02 +-0.02 s (+3, -3, -1%).
Guess tested: 20% of the power on the worst path (seed 2037, 24 dB uneven) falls outside today's reach. It did not help there: 10.30 -> 11.35 s at -6 dB,
5.46 -> 5.46 at 0 dB, unread at -12 both ways. Verdict: inconclusive on `measured`, no gain on `disturbed`. What holds back the uneven paths is still open.

## 22:44  iterate  loop fixes in a copy of the receiver: refit the path without a symbol's own evidence (+4 to +9% at -15 / -12 dB, harmful above -9 dB)
`limit/iterate/probe.py SNR SINCE 10 name:key=value,...` (subclass of the receiver; 10 signals a point, the same noise for every variant; white noise, steady
channel, 128 bytes; airtime in seconds, all with the give-up rule off unless "built"). pfit=0: after each decoder pass the path and noise are refitted from what
the decoder says of each symbol from elsewhere (`before`), not from its full belief, which contains the symbol's own sample and so agrees with the noise in it.
| variant | -15 dB | -12 dB | -9 dB | -6 dB | 0 dB |
| as built (give-up rule on) | 17.56 | 9.04 | 5.23 | 3.49 | 2.10 |
| give-up rule off | 15.83 | 8.94 | 5.18 | 3.42 | 2.10 |
| + pfit=0 ("fixB") | 15.16 | 8.36 | 5.08 | 3.72 | 2.37 |
| + pfit=0, feedback x 0.8, 20 passes, 6 path refinements before the first decode ("fixA") | 14.78 | 8.20 | (not run) | (not run) | (not run) |
| path fitted from the true symbols (genie, the ceiling for any path fix) | 12.97 | 7.73 | 4.70 | 3.26 | 2.04 |
In bit/data symbol at -15 / -12 dB: built 0.256 / 0.498, rule off 0.284 / 0.503, fixA 0.304 / 0.548, genie 0.347 / 0.582 (model, looped: 0.330 / 0.580).
Trace at -12 dB, 7.8 s (`trace.py -12 7.8 10 genie=0 pfit=0 pre=6 damp=.8`): the soft bits are now honest from pass 1 (claimed 0.167-0.197 against true 0.170-0.192),
the feedback is honest and rising through pass 5 (true 0.056 -> 0.189), where as built it peaked at 0.064 and went negative. It then hovers at the code's edge
(search gives 0.199 a bit, the true-path loop gets 0.229) and the decoder starts to over-claim again.
Why it hurts at strong signal: there a symbol's own soft bits are most of what is known about it, so leaving them out starves the refit; and the noise formula
for "beliefs drawn from this signal" then over-states the noise (scale pinned at 0.99-1.0). Variants at -12 / 0 dB: pfit=0 with the other noise formula (`nheard=1`)
8.61 / 2.24; search weights x 0.72 to undo the front end's over-sharp likelihoods (`wscale=.72`), nothing else: 8.61 at -12, 3.39 at -6 (rule off: 8.94, 3.42);
both together 8.44 at -12. None beats plain pfit=0 at -12 dB, whose over-stated noise happens to cancel the front end's sharpness inside the search.
Verdict: win at the weak end only; must be switched by signal strength (pfit=0 when the first soft bits claim under about 0.25 bit each). It closes a third to a
half of the gap to the true-path ceiling; the rest needs better path knowledge before the first decode.

## 22:47  calc  2 phases at 400 symbols/s in the receiver as built: +13% at -15 dB, holds on fading
`limit/calc/two.py` adds kinds to `explore/cpm.py` at run time (nothing outside `limit/` touched) and runs them on the
shared bench: `uv run --with numba --with numpy --with scipy python limit/bench.py --modem calc.two:two_rc --channel awgn
--snr=-15,-12,-9,-6 --trials 16 --seed0 2000 --jobs 2 --out limit/calc/bench_two.jsonl` (and `--channel moderate,measured
--snr=-12,-6 --trials 24`). `two_rc` = 2 phases, raised cosine over 3 symbols, 20 samples a symbol (400 symbols/s;
469-481 Hz by density, 403-406 Hz by total power), give-up rule off, known runs 0 1 1 0 1 (the default run has values up
to 3 and crashes a 2-phase modem). Airtime against `8hs2-patient` on the SAME trials (seed0 2000; baseline.jsonl):
- white noise: -15 dB 13.94 s against 15.76 (+13.0% rate, paired s.e. 2.8); -12 dB 7.59 against 8.46 (+11.5%, 2.7);
  -9 dB 4.93 against 5.06 for `8hs2` (+2.6%, 1.6); -6 dB 3.67 against 3.40 for `8hs2` (-7.5%, 1.0). 16 trials, all read.
- moderate fading: -12 dB 9.89 against 11.23 (+13.6%, 2.5); -6 dB 4.85 against 4.58 (-5.6%, 2.3). 24 trials, all read.
- measured paths: -12 dB 9.62 against 11.11 (+15.5%, 2.6); -6 dB 4.58 against 4.39 (-3.9%, 2.6). 24 trials, all read.
`two` = the same with today's half-sine pulse: 13.44 / 7.40 / 4.86 s at -15 / -12 / -9 dB (+17 / +14 / +4%), but that shape
sits on the 26 dB line (entry 22:42), so it is not the one to use.
Verdict: WIN below about -8 dB, with no receiver change and a search 32 times smaller; LOSS above. The calculation said
+35 / +29 / +18% for a one-pass binary reading and -1 / -2 / -6% as a whole at -15 / -12 / -9 dB; the receiver lands between,
which says its loop already recovers part, not all, of what one pass misses on 8 phases. Next: splice 8 phases (early)
and 2 phases (late) in one stream; try raised cosine x5 at 500 symbols/s, which on paper holds 3 dB further up.
## 22:46  code  a give-up rule that keeps the airtime (win), checked on signals it was not tuned on
`rules.new` in `limit/code/rules.py`: stop if the first pass hears under 0.45 of the message, the third under 0.85, the fifth under 1.0, or (from pass 5) nothing rose by 0.04 in 3 passes and the message is not nearly there.
Tuned on 1000-1011 (-12, -15 dB) and 7000-7013 (moderate fading -6, -12 dB). Checked by `check_rule.py` on benchmark seeds 7000-7011, 12 signals each, against today's rule (5% steps, 10 passes);
airtime, shorter/longer, work (listens x seconds, tries from 60% of the way on):
| | white -15 dB (16.07 s) | white -12 dB (8.68 s) | measured paths -9 dB (6.43 s) |
| rule off | -4.6% 7/0 x1.53 | -1.6% 4/0 x1.55 | -0.5% 2/0 x1.42 |
| new rule | -4.1% 7/0 x1.26 | -1.4% 3/0 x1.19 | -0.1% 2/1 x1.13 |
| new, 16 passes | -4.9% 10/0 x1.31 | -1.8% 5/0 x1.22 | -1.1% 4/1 x1.14 |
| new, 2.5% steps | -5.3% 12/0 x2.34 | -2.6% 12/0 x2.24 | -1.5% 11/0 x2.14 |
| new, both | -6.1% 12/0 x2.45 | -3.4% 12/0 x2.26 | -3.2% 12/0 x2.11 |
| rule off, both | -7.0% 12/0 x3.68 | -5.4% 12/0 x3.75 | -3.8% 12/0 x3.36 |
The cost of today's rule is a floor here (tries end 13% after the first read); the benchmark's 40 trials say 17.65 against 15.89 s at -15 dB. End-to-end benchmark runs of the new rule follow.


## 22:50  budget  what the 8hs2 signal carries on the bench's own fading paths, path known, ideal code (no receiver)
`cd limit/budget && uv run --with numba --with numpy --with scipy python ideal.py 40` -> `ideal.jsonl`, `ideal.log`. 40 paths a cell (seeds 2000-2039). Forward recursion over the
receiver's 64 states, each path as five copies 1.25 ms apart fitted to the noiseless signal (they miss 0.03% of its power on two-path channels, 1.3% on `measured`, 10% on the worst path),
noise white at 800 Hz, random symbols. Bit/s over a long stretch; "one message" = 1024 / mean airtime to gather 1024 bits.
| channel | dB | ergodic Shannon | signal, long run | known symbols paid | one bit at a time, one pass | paid, one message |
| awgn | -12 / -6 / 0 | 232 / 663 / 1404 | 194 / 423 / 640 | 170 / 370 / 558 | 129 / 321 / 528 | 167 / 358 / 534 |
| measured | -12 / -6 / 0 | 217 / 593 / 1241 | 167 / 361 / 569 | 146 / 316 / 497 | 113 / 273 / 467 | 144 / 314 / 485 |
| moderate | -12 / -6 / 0 | 210 / 561 / 1171 | 166 / 348 / 558 | 145 / 305 / 487 | 114 / 262 / 454 | 138 / 292 / 463 |
| disturbed | -12 / -6 / 0 | 210 / 561 / 1171 | 167 / 353 / 570 | 146 / 309 / 498 | 112 / 262 / 463 | 141 / 302 / 478 |
Checks: white noise reproduces CONTEXT.md (196 / 427, 171 / 373, 129 / 322) to 1%; two-path reproduces the project's flat-fade ceiling (344 / 550 at -6 / 0 dB) to 1-4%.
Verdict: echoes cost the signal nothing beyond flat fading. The alphabet keeps 79% of ergodic at -12 dB, 62% at -6 dB, 48% at 0 dB.

## 22:51  iterate  known symbols with the fixed loop: more of them lose, fewer of them win (steady channel only)
`probe.py -12 5.5 10 fixA_e20:thrifty=0,pfit=0,damp=.8,loops=20,pre=6,every=20 ...` (runs of 5 known symbols every N symbols; as built N = 40, 12.7% known).
Airtime, bit per DATA symbol, bit/s, 10 signals a point (seeds 100-109, the ones the fix was tuned on):
| -12 dB | every 20 (25%) | every 28 (18%) | every 40 (12.7%) | every 60 (8.5%) |
| fixed loop (fixA) | 9.31 s, 0.565, 113 | 8.61 s, 0.557, 122 | 8.20 s, 0.548, 128 | 7.79 s, 0.551, 135 |
| as-built loop, give-up rule off | 9.73 s, 0.541, 108 | | 8.94 s, 0.503, 117 | (running) |
| -15 dB, fixed loop | 16.70 s, 0.315, 63 | 15.09 s, 0.318, 69 | 14.78 s, 0.304, 71 | (running) |
Reading: with the as-built loop the rate per data symbol leans on the known symbols (0.503 -> 0.541 when they double); with the fixed loop it barely moves
(0.548 -> 0.565), so the airtime they cost is no longer repaid and thinning them wins: every 60 reads in 7.79 s at -12 dB, which is the true-path ceiling
of the 12.7% layout (7.73 s). Verdict: win on this channel, 10 signals, tuned seeds; needs the fading benchmark before anyone believes it there.

## 22:53  calc  2 phases: all four fading channels at -12 dB, and the 5-symbol pulse
Same bench, same seeds (seed0 2000), `calc.two:two_rc` against `8hs2-patient` on the same 24 trials at -12 dB:
quiet 11.75 s against 12.70 (+8.1% rate, paired s.e. 1.7); moderate +13.6% (2.5); disturbed 10.05 against 12.01 (+19.6%,
3.0); measured paths +15.5% (2.6). Against `8hs2` as shipped (give-up rule on): +25 / +19 / +39 / +18%. All read.
`calc.two:two_rc5` (raised cosine x5, 16 samples, 500 symbols/s, 64 histories; 500-508 Hz wide: over the line at fine
resolution), white noise, 16 trials: 15.53 / 7.85 / 4.55 / 3.31 s at -15 / -12 / -9 / -6 dB = +1% / +8% / +11% / +3% against
8 phases. `calc.two:two_rc5_18` (the same at 18 samples, 444 symbols/s, 445-452 Hz): 8.25 / 4.92 / 3.59 s at -12 / -9 / -6 dB
= +3% / +3% / -5%.
Verdict: 2 phases (3-symbol pulse, 400 symbols/s) WIN at -12 dB on every channel tried. The 5-symbol pulse is a LOSS
once made to fit the width: its gain at -9 and -6 dB came from the 500 symbols/s, which is over the line. Inside the
rule the 2-phase gain stops at about -8 dB.
Write-up of the whole track: `limit/calc/RESULTS.md`.

## 22:58  iterate  thinner known runs, both loops, steady channel (10 signals a point, tuned seeds 100-109)
`probe.py -12 5.0 10 fixA_e80:...,every=80 fixA_e120:...,every=120 fixA_e160:...,every=160 free_e60:thrifty=0,every=60 free_e80:thrifty=0,every=80`; same at -15 dB.
| known run of 5 every | 40 | 60 | 80 | 120 | 160 |
| -12 dB, fixed loop (fixA): airtime, bit/s | 8.20 s, 128 | 7.79 s, 135 | 7.91 s, 132 | 7.60 s, 138 | 7.81 s, 134 (9 of 10 read, numeric warnings in the fit) |
| -12 dB, as-built loop, give-up rule off | 8.94 s, 117 | 8.15 s, 129 | 8.35 s, 126 | | |
| -15 dB, fixed loop (fixA) | 14.78 s, 71 | 14.42 s, 73 | 14.01 s, 75 | 14.06 s, 75 | |
(as built, give-up rule on, every 40: 9.04 s / 116 bit/s at -12 dB, 17.56 s / 60 bit/s at -15 dB.)
Verdict: on a steady channel 12.7% known symbols is too many for either loop; every 80 (6.4%) is about the flat optimum, every 160 starts to break.
Fixed loop + every 80 against as built: +14% at -12 dB, +25% at -15 dB (bit/s). Being checked on fresh seeds and on fading with the shared benchmark
(`limit/iterate/fixed.py`: `auto`, `auto80`).

## 23:02  splice  one stream, two alphabets: built and checked against both parents
`limit/splice/cpms.py` (made from `explore/cpm.py` by `build.py`), factories in `splice/modems.py`. The stream starts as 8hs2 and at the known run nearest T turns to 2 phases at 400 symbols/s,
phase running on, coded bits continuing in the same order; one path fit and one noise track over both parts, one search per part.
Checks: unspliced 8 phases gives `8hs2-patient`'s airtimes trial for trial (awgn 4, disturbed 4, -12 dB), 2 phases throughout gives `calc.two:two_rc`'s (same cells);
the receiver's tables rebuild the sent samples to 1 part in 10000 across the join; power is constant through it. First look at T = 3.5 s, -12 dB, 4 trials:
awgn 7.68 s (8 phases 8.48, 2 phases 7.41), disturbed 11.94 (13.04, 10.73). Verdict: works; next, choose T.

## 23:04  iterate  the recipe, and two cautions on the numbers above
Recipe ("auto", `limit/iterate/fixed.py` + `probe.py:Probe.attempt`; nothing in explore/ or native/ was changed). In `explore/cpm.py:attempt`:
1. After the first soft bits `x` of a try are scaled (`honest`), take `claim = known_bits(x) / x.size`. If `claim >= 0.33` run the loop exactly as built.
2. Otherwise (weak signal): (a) before the first decode do 4 more path refinements, each `g = Q ** .5 * prior; Q, state = listen(z, g / g.sum(1, keepdims=True), prior, state)`,
   then recompute `x`; (b) allow 20 passes instead of 10; (c) at the end of each pass use
   `before = np.clip(now - x, -30, 30) * .8; prior[~known] = phases(before * sign); P[~known] = phases(before * sign)`
   in place of `P[~known] = phases(now * sign)`: the path and noise refit see only what the decoder says of a symbol from elsewhere.
3. Give-up rule off in all my runs (its thresholds were tuned for the as-built loop and it costs 2-10% by itself).
The measured claim at pass 0 is 0.06-0.11 at -15 dB, 0.14-0.27 at -12, 0.26-0.30 at -9, 0.39-0.45 at -6, 0.60 at -3, so the switch falls between -9 and -6 dB.
Cost: 12-14 s of work per signal at -15 dB against 4 s as built and 9 s with the give-up rule off; nothing at strong signal.
Caution 1: the "true-symbol path" ceiling is a little kind at -15 dB (0.347 bit/data symbol against the model's 0.330): a path fitted to the noisy signal along the
true symbols leans toward the truth. Take the model's looped figures (0.330 / 0.580 / 0.966) as the ceiling for this code.
Caution 2: every variant above was compared on the same 10 signals (seeds 100-109), which are therefore tuning seeds. Fresh numbers: shared benchmark, seeds 2000-2019,
running now (`limit/iterate/benchrun.sh auto 20`, `... auto80 20`).
Not built on the model: codes over 8-valued symbols, multi-level coding in stages. With the looped turbo code at 77-84% of the whole-signal figure on the model
and the receiver at 60-70%, the receiver's path loop was the larger and cheaper prize; I spent the time there.
## 23:03  code  hopeless tries passed over: same or less work than today, better airtime (win)
`lowcode.Cpm(rule=rules.new, loops=16, skip=4.)` (`codemodems:nimble`): after a try that heard too little, wait until what was heard, growing as time^4, could be enough. Whole receptions from the first possible try,
white noise -12 dB, 6 signals (`whole.py awgn -12 7000:7006 ...`), airtime and listens x seconds: today 8.62 s, 720; rule off 8.55, 1083; new rule 8.62, 874; new rule + skip + 16 passes 8.48, 694;
the same with 2.5% steps 8.38, 1035. Work is the solid number here, airtime is from 6 signals; 40-trial benchmark runs follow. Skipping harder (time^2) loses 1-4% airtime (`skip.py`).

## 23:03  code  repeating other bits below rate 1/5 (no gain), -15 dB, benchmark seeds 7000-7011, no rule, 2.5% steps, 10 passes, loop as built
Today 15.12 s. Repeating message bits only (`now/1`): 15.23 (+0.7% +-2.3; 7 shorter, 5 longer). Message bits only, but just on the weak third bit of each symbol (`now/w1`): 15.56 (+2.9% +-1.5; 3, 8). Loss or nothing.

## 23:03  code  scaling and decoder rounds at -6 dB (20 pairs, seeds 7000-7019, 2.5% steps, no rule, loop as built)
Today (honest .5, 3 rounds) 3.38 s. honest=0: +1.1% +-0.4 (1 shorter, 8 longer). honest=1: 0.0% (1, 1). One decoder round per pass: +1.2% +-0.4 (19 pairs; 1, 9). The scaling as set is right.


## 23:15  iterate  fresh seeds, shared benchmark, white noise: the fixed loop is +7% / +5% at -15 / -12 dB over "patient"; with known runs every 80, +6 to +26% over as built
`limit/iterate/benchrun.sh auto 20` and `... auto80 20` (= `limit/bench.py --modem iterate.fixed:auto --channel awgn --snr=S --since T --trials 20 --seed0 2000 --jobs 1`),
paired seed by seed with `limit/bench_runs/baseline.jsonl` by `limit/iterate/pair.py` (ddata environment). 20 signals a cell, seeds 2000-2019, never used for tuning.
Mean airtime in seconds (gain in bit/s over as built):
| receiver | -15 dB | -12 dB | -9 dB | -6 dB | 0 dB |
| 8hs2 as built | 17.84 | 8.65 | 5.09 | 3.43 | 2.14 |
| 8hs2-patient (give-up rule off) | 15.84 | 8.53 | - | - | - |
| auto: fixed loop at weak signal, as built above the switch | 14.80 (+20%) | 8.14 (+6%) | 5.04 (+1%) | 3.41 (+0.5%) | 2.14 (0%) |
| auto80: the same, known runs every 80 symbols (6.4% known) | 14.11 (+26%) | 7.73 (+12%) | 4.80 (+6%) | 3.20 (+7%) | 2.02 (+6%) |
Paired standard error of the difference to patient: 0.14 s at -15 dB (difference 1.04 s), 0.06 s at -12 dB (0.39 s). All 200 trials read, none wrong.
Percent of Shannon (500 Hz): auto80 58 / 57 / 53 / 48 / 36 at -15 / -12 / -9 / -6 / 0 dB against 46 / 50 / 49 / 45 / 34 as built.
Work per signal: 11-13 s at -15 dB against 4.2 s as built and 7.2 s patient; 8-9 s at -12 dB against 2.6 and 4.0; no more than patient from -6 dB up.
Verdict: win on white noise at every strength, nothing lost at strong signal. The loop fix by itself is smaller on fresh seeds at -12 dB (+5%) than on the tuned
ones (+9%); the thinner known runs add 5-6% everywhere. Fading paths running now (`benchfade.sh`).
## 23:14  code  scaling of the soft bits at -9 and -3 dB (nothing to gain, but it must stay), no rule, loop as built, 2.5% steps
-9 dB, 16 pairs: honest=0 +5.5% +-0.8 (0 shorter, 14 longer); honest=1 +0.9% +-0.6 (2, 7); today .5: 5.04 s. -3 dB, 20 pairs: honest=0 +0.6% +-0.4 (2, 7); honest=1 -0.5% +-0.2 (4, 0); today 2.61 s.

## 23:14  code  the weak-signal loop of limit/iterate (auto) with other codes, -15 dB, seeds 7000-7011, no rule, 2.5% steps
(ported as `lowcode.Cpm(weakfix=.33)`; same airtime as iterate's on 4 of 4 signals checked.) Loop as built 15.12 s; weakfix 14.49 (-4.2% +-0.9; 11 shorter, 0 longer); weakfix + g11 14.35 (-5.1% +-1.0; 11, 1).
g11 against repeats under weakfix: -0.9% +-1.4 (6 shorter, 2 longer), so not shown to help. Split code under weakfix: 3 pairs, all longer (17.7 against 14.1 s), stopped: loss.
Give-up rules under weakfix, replayed: today's rule +2.4 to 3.8%, `rules.new` +1.3%, the looser `rules.weak` +0.8% (tuned on these).


## 23:17  budget  the real receiver handed the true path, on the bench's fading channels (give-up rule off)
`limit/budget/run.py` (receiver patched at runtime in `common.py`; bench's messages, paths, noise), table by `pair.py`. 24 paired trials a cell, seeds 2000-2023, all read by the patched receivers.
"true path" = five copies fitted to the NOISELESS signal, plus the true noise level; "true symbols" = the iterate track's genie, a fit to the noisy signal. Bit/s = 1024 / mean airtime.
| channel | dB | ideal code, path known, known symbols paid | true symbols | true path | give-up off | as shipped | true path over give-up off, airtime |
| awgn | -12 / -6 / 0 | 168 / 357 / 533 | 136 / 318 / 496 | 130 / 312 / 488 | 118 / 300 / 480 | 117 / 298 / 480 | -8.7+-1.0 / -3.8+-0.7 / -1.8+-0.5% |
| measured | -12 / -6 / 0 | 153 / 303 / 467 | 121 / 265 / 417 | 113 / 256 / 412 | 92 / 233 / 385 | 90 / 231 / 384 | -18.3+-3.0 / -9.0+-2.6 / -6.6+-2.0% |
| moderate | -12 / -6 / 0 | 138 / 290 / 451 | 118 / 252 / 423 | 112 / 242 / 410 | 91 / 224 / 392 | 87 / 222 / 391 | -18.4+-2.1 / -7.7+-2.5 / -4.2+-1.0% |
| disturbed | -12 / -6 / 0 | 145 / 305 / 478 | 117 / 269 / 442 | 111 / 261 / 430 | 85 / 224 / 406 | 73 / 222 / 403 | -23.3+-1.8 / -14.3+-2.5 / -5.7+-1.1% |
Finding: the true-symbol fit BEATS the true path in every cell (2-6%): fitting to the noisy signal with the right answer absorbs noise in the right answer's favour. It is not a fair ceiling; use the true path.
True path only for the looks before the first decode, or only after it (-12 dB): measured 10.0+-1.9% / 17.3+-2.5%, moderate 12.4+-1.9% / 18.2+-2.1% of airtime saved. The refits inside the loop matter most.
Tuning and timing taken from the noiseless signal: no gain (-0.2+-0.3%, -1.0+-2.2%).

## 23:18  budget  how wrong the fitted path is (err.py, 24 trials a cell, at the airtime where the true-path receiver reads)
Error of (fitted - true path) x true signal, as a multiple of the noise in the same samples; first look (known symbols), after the two refinements before the first decode, last look of the loop:
| channel | -12 dB | -6 dB | 0 dB |
| awgn | 0.07 / 0.40 / 0.12 | 0.09 / 0.17 / 0.03 | 0.15 / 0.08 / 0.02 |
| measured | 0.08 / 0.45 / 0.19 | 0.13 / 0.29 / 0.12 | 0.29 / 0.23 / 0.11 |
| moderate | 0.08 / 0.44 / 0.21 | 0.10 / 0.26 / 0.10 | 0.17 / 0.16 / 0.04 |
| disturbed | 0.08 / 0.47 / 0.27 | 0.15 / 0.31 / 0.17 | 0.37 / 0.27 / 0.11 |
Signal itself is about 0.35 / 1.4 / 5.7 on this scale. With the true symbols the same fit errs by only 0.005-0.04, of which following the fade is 0.000-0.013: the smoothness of the fit and its five copies are not the problem.
Known symbols alone, right weights: lag 0.005-0.077 (largest on disturbed), noise 0.03-0.11, the unknown symbols 0.001-0.036. Strong and weak halves of the signal err alike.
True information per sent bit at the first decode, built / true path: -12 dB measured 0.121 / 0.165, moderate 0.122 / 0.168, disturbed 0.106 / 0.166; -6 dB 0.345 / 0.400, 0.346 / 0.389, 0.321 / 0.399; 0 dB 0.613 / 0.673, 0.620 / 0.658, 0.581 / 0.678.
Verdict: at weak signal the refinement from half-trusted guesses makes the path about five times worse than the known symbols alone left it. Next: test refinements that do not count a guess's own noise as signal.

## 23:22  splice  when to turn from 8 phases to 2: the whole curve (tuning seeds 5000-5015, 16 trials a cell, paired)
`limit/splice/tune.sh` -> `splice/out/tune.jsonl`, `tune.log`. Change in rate against 8 phases throughout with the give-up rule off (standard error 1-2.5 points in white noise and at -12 dB, up to 3.6 at -6 dB fading).
Trials that end before T are the 8-phase trials, copied. Tries started at 0.65 of the 8-phase airtime (saves time; no trial can read as early as that).
| cell | T = 2.5 s | 3.5 s | 5 s | 7 s | 2 phases throughout |
| awgn -15 | +8.8 | +7.2 | +2.7 | +5.0 | +12.5 |
| awgn -12 | +9.9 | +7.9 | +4.6 | +2.0 | +12.1 |
| awgn -9 | +1.6 | +1.0 | +0.3 | 0 | +2.4 |
| awgn -6 | -2.4 | 0 | 0 | 0 | -9.1 |
| awgn -3 | -1.2 | 0 | 0 | 0 | -22.1 |
| measured -12 | +8.8 | +7.2 | +5.0 | +3.4 | +12.5 |
| moderate -12 | +4.8 | +4.2 | +3.6 | +4.0 | +10.9 |
| disturbed -12 | +6.7 | +4.7 | +1.6 | +3.4 | +10.8 |
| measured -6 | -3.5 | -2.7 | -0.4 | 0 | -1.2 |
| disturbed -6 | -4.1 | -3.5 | -0.4 | 0 | -0.8 |
Verdict: a win, about 60% of the 2-phase gain at the weak end; T = 3.5 s chosen (nothing lost in white noise at -6 dB and up). It is a trade: at -6 dB on fading paths
it is about 3% behind both parents. Next: fresh seeds, and whether the join itself costs anything (same alphabet either side of a join).

## 23:23  budget  correction, and where the fitted path really loses: the first look's weights
Correction to the 23:18 entry: its verdict was wrong. The jump in path error during the two refinements is mostly error aligned with the noise; it costs only 2-10% of the information. `fix.py look`
(8 trials a cell): information per sent bit after the first look and after six refinements, -12 dB moderate 0.116 -> 0.116, disturbed 0.105 -> 0.094; 0 dB 0.582 -> 0.611, 0.538 -> 0.571.
So the refinements hurt a little at -12 dB, help at 0 dB, and most of the loss is there from the first look.
`first.py` (24 trials a cell): information per sent bit at the first look by what the search is given (in brackets: path error over signal):
| channel | dB | as built | as built, true noise level | same known symbols, right weights | 4 x the known symbols | true path |
| awgn | -12 / -6 / 0 | .139 (.20) / .402 / .705 | .143 / .404 / .707 | .169 (.07) / .437 / .736 | .182 / .455 / .754 | .182 / .455 / .757 |
| measured | -12 / -6 / 0 | .118 (.23) / .329 / .581 | .121 / .331 / .580 | .141 (.13) / .354 / .612 | .165 / .396 / .662 | .165 / .400 / .672 |
| moderate | -12 / -6 / 0 | .122 (.22) / .333 / .595 | .126 / .337 / .599 | .148 (.10) / .359 / .622 | .168 / .389 / .656 | .168 / .389 / .659 |
| disturbed | -12 / -6 / 0 | .116 (.24) / .319 / .547 | .119 / .322 / .550 | .130 (.18) / .341 / .609 | .162 / .392 / .668 | .166 / .400 / .679 |
"Right weights" = true noise level and true average power of each of the five copies, nothing else. The receiver starts from noise = signal = half of what arrives, power spread evenly over five copies,
fits once, and never refits on the known symbols with what it learned. That costs 12-21% of the information at -12 dB, 7-8% at -6, 4-11% at 0. The noise level handed to the SEARCH matters little (2-3%).
Learning the weights in the receiver (`fix2.py look`, 10 trials): repeating the known-symbols-only fit three times (kno3) lifts the first look at -12 dB from 0.143 / 0.118 / 0.124 / 0.111 to 0.166 / 0.138 / 0.142 / 0.113
(awgn / measured / moderate / disturbed), and at 0 dB from 0.708 / 0.600 / 0.623 / 0.567 to 0.730 / 0.625 / 0.637 / 0.599; at -12 dB the two built-in refinements then only take away (0.142 -> 0.128 on moderate).
A likelihood search for the powers (mle) is no better than kno3. Next: airtime.

## 23:28  splice  16 phases first, then 8, then 2 (tuning seeds 5000-5015, 16 trials a cell, white noise, turn to 2 phases at 2.5 s)
`limit/splice/sweep.py 5000 16 limit/splice/out/tune16.jsonl x06_25,x10_25,x14_25 awgn:6,9,3,0`. Change in rate against 8 phases throughout:
| 16 phases until | +9 dB | +6 dB | +3 dB | 0 dB |
| 0.6 s | 0 | +1.6 | -3.3 | -2.7 |
| 1.0 s | +13.2 | +3.8 | -2.7 | -3.0 |
| 1.4 s | +16.5 | +4.4 | -0.3 | -2.1 |
Verdict: a win only from about +5 dB, and it costs 2-3% at 0 dB (part of the 0 dB loss belongs to the turn at 2.5 s, not to the 16 phases). 8 phases are not far behind because
the first try possible (rate .93) is at 1.61 s. 1.4 s is the best length tried. Next: fresh seeds with the turn at 3.5 s.
## 23:26  code  real parity against repeats at -18 dB with the weak-signal loop (no gain)
10 pairs, seeds 7000-7009, no rule, 2.5% steps: g11 29.68 s, repeats 29.77 s (-0.3% +-2.5; 4 shorter, 5 longer). With the loop as built it was a 5-6% loss (other seeds), so the better loop removes the loss, but the 5-7% the codes
alone gain still does not show. Verdict on parity below rate 1/5: not worth adopting on this evidence.


## 23:28  iterate  fresh seeds, shared benchmark, fading at -12 dB: the fixed loop holds (+8% over patient, +10 to +22% over as built); thinner known runs do not
`limit/iterate/benchfade.sh auto 16`, `... auto80 16` (bench defaults, seeds 2000-2015), paired with the baseline by `pair.py`. Mean airtime, 16 signals a cell, all read:
| -12 dB | as built | patient | auto (fixed loop, known runs every 40) | auto80 (every 80) |
| measured paths | 11.47 s | 11.26 s | 10.40 s (+10% / +8%; paired s.e. to patient 0.12 s) | 10.70 s (s.e. 0.7 s) |
| disturbed (2 ms, 1 Hz) | 13.84 s | 12.20 s | 11.34 s (+22% / +8%; paired s.e. 0.15 s) | 13.80 s (s.e. 1.9 s; some signals take far longer) |
auto: 44% and 42% of the path's Shannon figure on measured and disturbed (as built 37% and 36% over 40 signals).
Thin known runs on fading also provoke numeric warnings in the path fit (`power` reaching zero in `gmsk.py:fit_path` when a stretch has neither known
symbols nor firm beliefs): a floor is needed there before anyone thins the runs.
Verdict: the loop fix is a win on white noise, measured and disturbed paths alike at -12 dB. Thinner known runs are a steady-channel win only (+5-6%) and a
loss on harsh fading: keep every 40 unless the spacing can follow the channel. Work per signal 18-23 s against 4-5 s as built (7-8 s patient).
## 23:33  code  the new give-up rule and skipping on the shared benchmark, 40 paired trials a cell (win on weak signals, nothing lost elsewhere)
`PYTHONPATH=limit/code uv run ... limit/bench.py --modem codemodems:nimble --trials 40 --seed0 2000`; `limit/code/verdict.py` pairs it with bench_runs/baseline.jsonl. 128 bytes, code and signal unchanged. nimble = new rule, up to 16 passes, hopeless tries skipped, 5% steps.
| cell | today | nimble | change, shorter/longer of 40 | rule off | work a trial, s: today, nimble |
| white -15 | 17.65 | 15.92 | -9.8% +-3.3, 19/1 | 15.89 | 4.2, 5.4 |
| white -12 | 8.86 | 8.69 | -1.9% +-0.6, 12/1 | 8.62 | 2.6, 2.8 |
| white -9 / -6 / -3 / 0 | 5.14 / 3.42 / 2.60 / 2.13 | 5.11 / 3.40 / 2.59 / 2.14 | -0.6 / -0.6 / -0.6 / +0.6% (+-0.3 to 0.8) | - | 1.6, 2.1 / 1.1, 1.4 / 0.8, 1.1 / 0.6, 0.8 |
| quiet -12 | 13.30 (39 read) | 11.80 (40) | -11.3% +-4.9, 16/2 | 11.73 | 4.3, 3.2 |
| moderate -12 | 11.50 | 11.11 | -3.4% +-2.2, 12/2 | 11.13 | 4.1, 4.5 |
| disturbed -12 | 13.77 | 12.05 | -12.5% +-3.8, 20/2 | 12.10 | 4.1, 5.0 |
| measured -12 | 12.10 (39) | 12.04 (39) | -0.5% +-1.1, 9/3 | 11.91 | 5.7, 5.1 |
`ladder` (rule only, 10 passes, no skipping): white -15 15.93 (17/0), -12 8.72 (10/0). `eager` (rule, 16 passes, 2.5% steps): white -15 15.51 (-12.1%, 35/5), -12 8.52 (-3.8%, 40/0), at 2.7x the work of today.
Work is wall time on a shared machine, so rough.


## 23:38  iterate  fading, the rest of the cells: moderate -12 dB wins; at -6 dB the fixed loop costs 2-4% on fading paths (switch set too high), thin known runs fail on disturbed
Same runs as the last entry (16 signals a cell, seeds 2000-2015, paired). Mean airtime:
| cell | as built | patient | auto | auto80 |
| moderate -12 dB | 11.86 s | 11.12 s | 10.35 s (+15% / +7.5%; paired s.e. to patient 0.23 s) | 9.68 s (+22% / +15%) |
| measured -6 dB | 4.39 s | 4.34 s | 4.41 s (-0.5% / -1.6%; s.e. 0.04 s) | 4.30 s (+2% / +1%) |
| disturbed -6 dB | 4.49 s | 4.45 s | 4.65 s (-3.4% / -4.4%; s.e. 0.12 s) | 5.81 s (-23%) |
Reading: on fading paths at -6 dB mean strength the first soft bits often claim under 0.33 bit each, so the weak-signal loop is chosen where it does not help
(on white noise it is never chosen at -6 dB and costs nothing). Verdict: loss of 2-4% at -6 dB on fading as the switch stands; trying the switch at 0.25
(`iterate.fixed:auto25`). Known runs every 80: -23% on disturbed at -6 dB, so that part is withdrawn for anything but calm channels.

## 23:43  budget  receiver changes aimed at the path fit, airtime on fading (24 paired trials, seeds 2000-2023, give-up rule off everywhere)
`limit/budget/fix2.py air ...`, `fix3.py`; table by `pair2.py`. kno3: known-symbols-only fit repeated three times so it learns noise level and power per copy; pre0 / pre2: refinements from guesses before the first
decode; own0: iterate's refit without a symbol's own evidence (pfit=0); half: pfit=.5; em: a guess's uncertainty counted as signal power, not as noise. Airtime saved against the give-up-off receiver:
| | measured -12 | moderate -12 | measured -6 | moderate -6 | disturbed -6 |
| kno3+pre0 | +4.0+-0.9% | +3.5+-0.8% | | | |
| own0 | +6.7+-0.8% | +6.4+-1.5% | | | |
| kno3+pre0+own0 | +7.3+-1.1% | +7.4+-1.5% | -4.7+-1.5% | -7.0+-1.1% | -8.8+-2.1% |
| kno3+pre2 | | | -1.2+-1.1% | +1.1+-1.7% | -1.1+-1.1% |
| kno3+pre2+half | | | | +0.2+-1.7% | -2.0+-1.0% |
| kno3+pre2+em | | | | | -5.4+-2.4% |
| em | +2.8+-0.8% | | | | |
| (true path, for scale) | +18.3 | +18.4 | +9.0 | +7.7 | +14.3 |
Verdict: own0 is a win at -12 dB on fading as in white noise, a loss at -6 dB. The better start is a small win at -12 dB alone and adds about nothing on top of own0; nothing here helps at -6 dB. Clearly less than the
12-20% more information at the first look promised: the refits inside the loop undo it. At -12 dB these close about 40% of the gap to the true path.
What separates the true-path receiver from the ideal code (`extras.py`, 20 trials, -6 dB): awgn 313 bit/s; trying every 1% instead of 5%: 319; 512-byte messages: 332 (ideal 370 long run); one pass only: 248. moderate: 246, 251 with 1% tries,
194 with one pass. Undoing the front end's over-sharp weights (x 0.72) changes nothing (312, 247). The 512-byte run on moderate was not completed.

## 23:45  iterate  the switch at 0.25: weak-signal gain kept, the -6 dB fading cost gone (recommended form: `iterate.fixed:auto25`)
`limit/bench.py --modem iterate.fixed:auto25 --channel C --snr=S --trials N --seed0 2000 --jobs 1`, paired with the baseline (`pair.py`). Mean airtime:
| cell (signals) | as built | patient | auto25 |
| white noise -12 dB (20) | 8.65 s | 8.53 s | 8.14 s (+6% / +5%) |
| white noise -9 dB (20) | 5.09 s | - | 5.04 s (+1%) |
| disturbed -12 dB (16) | 13.84 s | 12.20 s | 11.34 s (+22% / +8%) |
| measured -6 dB (16) | 4.39 s | 4.34 s | 4.34 s (+1% / 0%) |
| disturbed -6 dB (16) | 4.49 s | 4.45 s | 4.47 s (+0.6% / -0.3%) |
Not rerun with 0.25: white noise -15 dB and measured / moderate -12 dB (the first soft bits there claim 0.06-0.2 bit, far under either switch, so the `auto`
figures stand: 14.80 s against 17.84 / 15.84; 10.40 against 11.47 / 11.26; 10.35 against 11.86 / 11.12), and white noise -6 / 0 dB (never weak; as built).
Caution: 0.25 was chosen after seeing these same -6 dB fading signals with 0.33, so those two cells are not fresh for that one number.
Verdict: win. Today's code and labels with the repaired loop: +5 to +8% over patient and +6 to +22% over as built at -15 / -12 dB on white noise, measured,
moderate and disturbed paths; nothing lost from -9 dB up. Work at weak signal 3-5 times as built (2-3 times patient). Not ported to Rust; give-up rule not re-tuned.
What is left between this and the model's looped figure (0.330 / 0.580 bit per data symbol at -15 / -12 dB; receiver now 0.304 / 0.553): path knowledge before
the first decode, and the decoder's over-claiming at its edge.
## 23:48  code  everything together: weak-signal loop + rule + skipping, with and without real parity below rate 1/5 (win at -12 and -15 dB, small loss at -9)
Benchmark, 40 paired trials a cell, seeds 2000-2039, against today's modem. joined = `lowcode.Cpm(variant="g11", rule=rules.weak, loops=16, skip=4., weakfix=.33)`; joined5 = the same with repeats (variant="now").
| cell | today | joined | shorter/longer | joined5 |
| white -15 | 17.65 | 14.73 (-16.6% +-3.6) | 36/2 | 15.02 (-14.9%, 35/1) |
| white -12 | 8.86 | 8.28 (-6.6% +-1.3) | 33/2 | 8.34 (-5.9%, 33/3) |
| white -9 | 5.14 | 5.25 (+2.1% +-0.6) | 6/22 | not run |
| white -6 | 3.42 | 3.42 (+0.1% +-1.3) | 11/2 | not run |
| white 0 | 2.13 | 2.15 (+1.2% +-0.8) | 2/5 | not run |
| disturbed -12 | 13.77 | 11.56 (-16.0% +-3.6) | 31/1 | not run |
The -9 dB loss is not the parity (those bits are never reached there; nimble gains 0.6%), so it is the switch to the weak-signal loop at 0.33 claimed bit, which looks too high. Try 0.25. Not run.
Real parity against repeats in this loop (`parity.py`), -15 dB, 80 pairs (seeds 2000-2039 and 5000-5039): 14.69 against 15.05 s, -2.4% +-0.9 (39 shorter, 21 longer); -12 dB, 40 pairs: -0.7% +-0.4 (9, 3).
This replaces the earlier "not worth adopting" (12 pairs): a small win at -15 dB with the better loop. At -18 dB still nothing (10 pairs), and with the loop as built a loss there. Do not adopt the parity without the loop.


## 23:49  budget  disturbed at -12 dB: the last cells, and the budget's conclusion
`fix2.py air`, `fix4.py air disturbed -12 24 every20`; 24 paired trials, seeds 2000-2023, airtime saved against the give-up-off receiver (85 bit/s):
own0 +5.9+-1.1% (91 bit/s), kno3+pre0+own0 +3.9+-1.3%, kno3+pre0 -1.0+-1.5%, twice as many known symbols (runs every 20 symbols, not 40) -5.7+-1.8% (81 bit/s: LOSS).
True path before the first decode only +16.0+-1.4%, after it only +22.9+-1.8%, throughout +23.3+-1.8%. The give-up rule costs 16+-6% here (a few trials that run on), 2-5% on the other fading channels at -12 dB, under 1% above.
Verdict on kno3 (better start): win of 4% on measured / moderate, nothing on disturbed, nothing on top of own0. On fading own0 at -12 dB is worth 6-7%, about a third of the gap to the true path (18-23%).
Budget: at -6 and 0 dB the signal's alphabet is the largest step on every channel; at -12 dB alphabet, code/loop with the path known, and path fit each take about a fifth.
Caveats: the variants above were chosen and measured on the same seeds, so confirm on fresh ones before adopting; "true path" rows still pay for the front end and the 5% try step.

## 23:52  splice  8 phases until 3.5 s, then 2: fresh seeds, 40 trials a cell, bench rules
`limit/splice/sweep.py 2000 40 limit/splice/out/final.jsonl t35,two ...` (log `splice/out/final.log`; factory `splice.modems:t35`). Paired with `8hs2-patient` on seeds 2000-2039; the first 16-24 trials of
"2 phases throughout" are calc's own. bit/s, change in rate (standard error). Nothing read wrong, no false claims; one trial of 8 phases (measured -12) unread, none of the others.
| cell | 8hs2-patient | t35 | 2 phases throughout |
| awgn -15 | 64 | 69, +7.6% (1.1) | 73, +13.5% (1.4) |
| awgn -12 | 119 | 128, +8.1% (1.1) | 134, +13.0% (1.3) |
| awgn -9 | 200 | 202, +1.0% (0.7) | 209, +4.3% (0.9) |
| awgn -6 | 301 | 301, 0 | 278, -7.6% (0.8) |
| awgn -3, 0 | 396, 481 | the same | not run |
| measured -12 | 86 | 96, +11.3% (2.8) | 100, +16.8% (2.7) |
| moderate -12 | 92 | 96, +4.2% (2.0) | 104, +12.9% (1.8) |
| disturbed -12 | 85 | 91, +7.0% (1.1) | 100, +18.2% (1.8) |
| measured -6 | 232 | see log | 219, -5.5% (2.9) |
| moderate -6 | 230 | 224, -2.4% (1.0) | 217, -5.7% (1.5) |
| disturbed -6 | 219 | 223, +1.4% (0.9) | 224, +2.1% (1.8) |
| measured, moderate, disturbed 0 | 389, 406, 407 | +0.3, 0, 0 | not run |
Verdict: win at -12 dB and below on every channel, level elsewhere, one small loss (moderate -6 dB). It keeps about 40-65% of the 2-phase gain.
Correction to the 23:22 entry: one tuning trial of 2 phases throughout (measured -12) did sit on the 0.65 starting point, so that column may be a hair low there.

## 23:53  splice  16 phases for 1.4 s, 8 until 3.5 s, then 2: fresh seeds, 40 trials, white noise
Factory `splice.modems:x14_35`, same files. Against `8hs2-patient`: +9 dB 750 against 635 bit/s, +18.2% (0.4); +6 dB 651 / 625, +4.1% (0.6); +3 dB 559 / 573, -2.4% (0.6); 0 dB 470 / 481, -2.3% (0.7);
-6 dB 286 / 301, -4.9% (1.0). Verdict: a loss unless listeners above about +5 dB matter; fading not run.

## 23:54  splice  one honesty scale for both parts is good enough
`splice/calib.py`, tries at 0.85 of the needed airtime (awgn -15, 10 signals; disturbed -12, 12). Truth over claim of the soft bits after the common scale: 8-phase part 1.04 falling to 0.88 over 10 passes,
2-phase part 0.87-0.92 throughout. The parts differ by at most 0.18, on pass 2. Verdict: no separate scale built; the 2-phase part claims about 10% too much.
## 23:53  code  switch point of the weak-signal loop lowered to .25 (win), and generator 11 alone (loss), 40 paired trials a cell, seeds 2000-2039
`codemodems:joined25` (joined with weakfix=.25): white -9 dB 5.13 s, -2.2% +-0.6 against joined (19 shorter, 3 longer), level with today (-0.2% +-0.4); -12 dB the same as joined in all 40 (8.28 s). So 0.33 was the cause of the -9 dB loss. -15 dB and other cells not run with .25.
`codemodems:joined7` (one new generator, octal 11, rate 1/7): white -15 dB 15.13 s, +2.7% +-1.1 against joined (7 shorter, 20 longer), no better than repeats (+0.7% +-1.0). The rate-1/11 set 15, 17, 11, 7, 5 stays.
Recommended: joined25.


## 23:56  iterate  round 2: path refit from beliefs that leave out each symbol interval's own samples (loss, and why)
Idea: a middle way between the as-built refit (beliefs contain the sample's own noise) and pfit=0 (only the decoder's word, which starves the refit at strong
signal): inside the search, form for every interval the believed signal from the forward message into it, the prior of its new symbol and the backward message
out of it, leaving out that interval's own likelihood (`probe.py:search2`, class `Loo`); fit path and noise to that with the "not drawn from this signal" noise formula.
`probe.py -6 2.2 10 L1:thrifty=0,loo=1 L1r:thrifty=0,loo=1,relook=1` (white noise, tuned seeds 100-109): 7.46 s and 7.28 s against 3.42 s as built (scale 0.38-0.44).
`loocheck.py -6 3.5` and `-12 8` (one signal, the looks before the first decode; rho = true signal on believed signal, 1 if honest):
- -6 dB: leave-one-out rho 0.89 at the first look, then 0.71, 0.69, 0.67 with mean square 0.79; fitted strength 0.65 -> 0.87 (true 0.70), noise 0.69 -> 0.59 (true 0.71).
- -12 dB: rho 0.74 then 0.44; fitted strength 0.96 -> 2.6 (true 0.8-1.0); noise 2.5 -> 1.8 (true 2.74).
Why: the receiver keeps 3 samples a symbol of noise filtered to +-285 Hz, so neighbouring samples share noise (about 0.35 one sample apart) and echoes of +-2
samples carry each interval into the next. Leaving out one interval therefore does not leave out its noise; the beliefs still agree with it, the fit grows the
path and shrinks the noise, and the loop runs away. A leave-out wide enough to be clean (three intervals) keeps almost nothing but the decoder's word, i.e. pfit=0.
Verdict: loss; dropped. It says where a real fix would have to start: noise samples that are independent (a front end matched to 800 Hz sampling) before any
scheme that separates a sample from the beliefs it helped form.

## 23:57  calc  dense opening: what a search of today's size reads from the filtered shapes (paper)
`cd limit/dense && uv run --with numba --with numpy --with scipy python reduced.py` -> `reduced.log`, `reduced.jsonl`.
The exact search of "8 phases, half sine x2, then a 2-symbol filter" covers 4 symbols (32768 histories). A reduced search
covers fewer; the symbols it leaves out are averaged over in its table and what that misses is counted as noise (a lower
bound on the rate, exact when nothing is left out). 359 symbols/s, ripple 0.81 dB, white noise, 2500-6000 symbols, bit/s
at -6 / -3 / 0 / +3 / +6 / +9 dB (today's 8hs2: 425 / 538 / 642 / 737 / 790 / 800 as a whole, 366 / 492 / 607 / 714 / 785 / 800 one bit
at a time, one pass):
| search | misses | as a whole | gain | one bit at a time | gain |
| exact, 32768 | nothing | 441 / 593 / 732 / 868 / 991 / 1063 | +4 / +10 / +14 / +18 / +25 / +33% | 327 / 481 / 637 / 782 / 924 / 1041 | -11 / -2 / +5 / +9 / +18 / +30% |
| 4096, oldest symbol left out | -37 dB | 431 / 582 / 723 / 859 / 988 / 1063 | +1 / +8 / +13 / +17 / +25 / +33% | 323 / 471 / 629 / 774 / 929 / 1052 | |
| 512, oldest and newest left out (the middle two) | -32 dB | 433 / 585 / 725 / 863 / 990 / 1066 | +2 / +9 / +13 / +17 / +25 / +33% | 332 / 481 / 631 / 778 / 932 / 1054 | -9 / -2 / +4 / +9 / +19 / +32% |
| 512, two oldest (or two newest) left out | -8 dB | 334 / 408 / 400 / 248 / fails | | | |
Verdict: WIN. A search of today's size keeps all of the gain provided its two symbols sit in the MIDDLE of the filter
(the filter must be symmetric about the search window; off-centre it collapses). Differences between the three good rows
are inside the noise of these runs (1%).
Others, with a 512-history centred search unless said: 8 phases with a rectangular glide through the same filter (323
symbols/s, ripple 1.08 dB): +0 / +7 / +11 / +13 / +17 / +21% as a whole, -4 / +4 / +9 / +13 / +16 / +20% one bit at a time: better
one pass, worse as a whole from +3 dB. 4 phases through the filter (367/s, 64 histories): +2 / +6 / +5 / -2 / -7 / -8%: too few
bits a symbol for strong listeners. 16 phases through the filter (359/s, 4096 histories): +2 / +9 / +14 / +18 / +29 / +47% as
a whole but -17 / -10 / -4 / +2 / +13 / +32% one bit at a time: only better than 8 phases above +6 dB.
8 phases with step 3/16 (round 1: +7% at -6 dB, nothing at 0 dB, a loss above) is not a shape for strong listeners: dropped.
## 00:01  final  first merge: rule, skip, 16 passes, weak-signal loop at 0.25, parity, and the 8-then-2-phase stream in one modem (`limit/final/modem.py`)
`limit/final/same.py`, 4 benchmark signals a pair, airtimes identical in all: plain = 8hs2 (disturbed -12), patient = 8hs2-patient (white -12), splice = splice.modems:t35 (measured -12), no_splice = codemodems:joined25 (white -15).
The weak-signal switch now counts claimed bits per second of data (200, which is 0.25 per bit of 8 phases), since a bit of the 2-phase part is worth more. Grid running (`limit/final/GRID.md`).


## 00:02  iterate  round 2, strong-signal knobs on top of auto25 (no gain), tuning seeds 1000-1011, 12 signals a cell, shared benchmark
`limit/iterate/tune.sh NAME "channel snr" ...` (bench, `--seed0 1000 --trials 12`). Mean airtime in seconds:
| variant | disturbed -6 | moderate -6 | measured -6 | measured 0 | disturbed 0 |
| auto25 | 4.62 | 4.50 | (not run) | 2.57 | 2.55 |
| + strong-signal refit beliefs scaled by 0.7 (`trial_tmp`) | 4.62 | 4.48 | (not run) | 2.58 | (not run) |
| + first look repeated 3 times on the known symbols, budget's kno3 (`trial_kno`) | 4.65 | (not run) | 4.54 | 2.58 | 2.54 |
Verdict: nothing in either, within 0.6% everywhere; agrees with budget's finding that a better first look is undone by the loop. Not adopted.

## 00:03  iterate  addendum to the leave-one-interval-out loss: -12 dB
`probe.py -12 5.5 10 L1:thrifty=0,loo=1 L2:thrifty=0,loo=1,auto=.25,damp=.8,loops=20,more=4` (white noise, tuned seeds 100-109): 23.50 s and 25.05 s against 8.94 s
as built with the give-up rule off (scale pinned at 0.30-0.31). Worse at weak signal than at strong, as the runaway in `loocheck.py -12 8` predicted. Loss.

## 00:06  calc  dense opening in the receiver as built: first looks on the tuning seeds (seed0 1000, 12 trials a cell)
`limit/dense/modems.py` (factories), `tune1.sh` / `tune2.sh` / `tune3.sh` -> `limit/dense/tune.jsonl`. Airtime in s, against
`8hs2-patient` on the same trials (white noise 3.40 / 2.17 / 1.67 at -6 / 0 / +6 dB; measured 4.46 / 2.57 / 1.96; disturbed
4.60 / 2.55 / 1.86). All dense throughout, all read.
- `f22`: today's 8 phases at 22 samples (363.6 symbols/s) through a 2-symbol filter, cut-off 0.45, receiver UNTOUCHED (the
  path fit takes the filter for an echo), 512 histories: white 3.73 / 1.89 / 1.32. Its width is 500 / 504 / 506 Hz by density
  at the three resolutions: on the line. So:
- `g22`: the same with cut-off 0.40: 485 / 496 / 496 Hz by density (exactly today's readings), 391-398 Hz by total power,
  ripple 0.86 dB over a long run (0.91 dB on the bench's frames) (`width.py`). White 3.77 / 1.91 / 1.33 = -10% / +14% / +26%;
  measured 4.88 / 2.40 / 1.72 = -9% / +7% / +14%; disturbed 5.18 / 2.47 / 1.67 = -11% / +3% / +11%.
- `f22w`: f22 with the search widened to 4096 histories: white 3.61 / 1.88 / 1.32. 3% better at -6 dB only, 4 times the work:
  LOSS for the price, as the paper said.
- `k22`: the receiver KNOWS the filter (`cpmf.py`, a copy with the filter in its table; `CHANGES.md`). First try was a
  LOSS (white 2.29 / 1.85 at 0 / +6 dB): the receiver takes each sample's power to be 1, and a rippling table looked to it
  like noise. With that mended: white 3.68 / 1.90 / 1.37, measured 0 dB 2.45: the same as g22. Inconclusive, no gain: the
  five path copies are not what limits it.
- `r25`: rectangular glide, 320 symbols/s, same filter (ripple 1.15 dB): white 3.89 / 1.98 / 1.42. LOSS against g22.
- `p16`: 16 phases, today's pulse and rate (4096 histories): white 2.17 / 1.54 at 0 / +6 dB = 0% / +8%. LOSS against g22.
- `raw22`: no filter, 676 Hz wide, NOT legal, for scale: white 1.66 / 1.24 at 0 / +6 dB = +31% / +35%. The filter that makes
  it legal costs half of that at 0 dB.
Verdict: g22 is the shape; nothing in the receiver needs to change. Next: fresh seeds, 40 trials a cell.

## 00:07  iterate  round 2: guesses before the first decode trusted more (no gain), tuning seeds 1000-1011, 12 signals a cell
`tune.sh trial_t7 ...`, `tune.sh trial_t7p4 ...`: the refinements before the first decode use `Q ** .7` instead of `Q ** .5`, with two or four refinements.
| variant | disturbed -6 | disturbed 0 | measured 0 |
| auto25 | 4.62 s | 2.55 s | 2.57 s |
| trust .7, two refinements | 4.65 | 2.56 | 2.56 |
| trust .7, four refinements | 4.62 | 2.55 | 2.59 |
Verdict: nothing. Four strong-signal knobs (this, the 0.7 scaling of refit beliefs, the repeated first look, the leave-one-interval-out refit) have now moved the
airtime at -6 / 0 dB by under 1% or made it worse. `iterate.fixed:best` is therefore frozen as auto25; verdict cells running (`verdict.sh`, seeds 2000-).

## 00:13  splice  what the join costs, and T = 2.5 and 5 s on the fresh seeds (seeds 2000-2039, 40 trials a cell)
Log `limit/splice/out/final2.log`. A join with the same alphabet on both sides (`splice.modems:jj8`, `xjj2`), rate against the unspliced parent: 8 phases +0.2% (1.0) at awgn -15 dB, +0.4% (1.2) at disturbed -12;
2 phases 13.87 s against 14.00 and 10.32 against 10.24. So path fit, timing and the restarted search cost nothing measurable. Width of 0.128 s windows centred on the join (`splice/width.py`, 300 sends):
500 Hz by density, 391 by total power, against 484 / 391 in the 8-phase part and 484 / 406 in the 2-phase part (steps of 16 Hz).
Changing alphabet does cost something on some paths. Expected airtime T + (1 - T / t8) * t2 from each trial's two parents, against measured t35: awgn -15 +2.5% (1.3), -12 -0.6% (0.8), -9 +0.4% (0.6);
measured -12 +0.4% (1.6), moderate -12 +4.3% (1.9), disturbed -12 +5.0% (1.3); measured / moderate / disturbed -6 +1.0 / +2.3 / 0.0%. Cause not found (not the join, not the common honesty scale).
Other switch times against `8hs2-patient`: | cell | 2.5 s | 3.5 s | 5 s |
| measured -12 | +9.1 (3.1) | +11.3 (2.8) | +7.1 (2.0) |
| disturbed -12 | +7.9 (1.3) | +7.0 (1.1) | +4.2 (1.1) |
| measured -6 | -1.8 (1.4) | -0.1 (0.8) | 0.0 (0.4) |
| moderate -6 | -5.2 (1.1) | -2.4 (1.0) | -0.7 (0.8) |
| disturbed -6 | -0.3 (1.1) | +1.4 (0.9) | +0.8 (0.7) |
Correction to 23:52: t35 keeps 33-67% of the 2-phase gain at -12 and -15 dB (moderate 33, disturbed 38, awgn 56-62, measured 67), not 40-65%.
Verdict: T = 3.5 s stands; 5 s is the choice if nothing may be lost at -6 dB on fading paths. Next: merge with `iterate`'s repaired loop and choose T again.
## 00:20  final  what the merge showed first: two faults of the give-up rule and the skipping, both mended (40 paired trials a cell, seeds 2000-2039)
1. Skipping could jump far too far after one try that heard next to nothing by bad luck (white -6 dB seed 2028: 3.35 -> 4.95 s; -9 dB seed 2030: 5.2 -> 7.68; moderate -6 seed 2000: 5.73 -> 8.47). Now never further than 12%, two tries.
   `final` at white -9 / -6 dB went from 5.14 / 3.45 to 5.07 / 3.40 s. `codemodems:nimble` and `joined*` still have the fault.
2. The standstill test and the bars .45 / .85 / 1.0 cost 1.5% at moderate -6 dB (4.53 s against 4.46 patient, 0 shorter, 9 longer). With .4 / .8 / .9 and no standstill test on strong signal: 4.47 s (+0.2% +-0.6; 7/6).
What is left at moderate -6 dB is the turn to 2 phases at 3.5 s: `splice` alone +2.4% +-1.1 airtime (4/17), as the splice track found. A later turn (4.5 s) is being measured against it.
`iterate.fixed:best` turned out to be auto25, which is the weak loop already merged; nothing to add from that track.


## 00:24  calc  dense opening, fresh seeds: wins from -3 dB in white noise, only from about +3 dB on fading
`limit/dense/final.sh`, `final_b.sh`, `base.sh` -> `limit/dense/final.jsonl`; `plan.py` pairs the trials. `dense.modems:g22`
= today's 8 phases and pulse at 22 samples a symbol (363.6 symbols/s) through a 45-tap symmetric low-pass (2 symbols,
cut-off 0.40 symbol rates), dense THROUGHOUT, receiver `explore/cpm.py` untouched (512 histories, give-up rule off).
Width 485 / 496 / 496 Hz by density at the three resolutions, 391-398 Hz by total power; peak over mean 0.90 dB on the
bench (paid: the bench scales by peak). Against `8hs2-patient` on the same trials, seed0 2000 (airtime s; bit/s = 1024 /
mean airtime; change in rate with its paired standard error):
| channel | dB | trials | 8 phases s | dense s | bit/s 8 phases -> dense | change |
| white | -12 | 24 | 8.65 | 10.57 | 118 -> 97 | -18.2% +-1.3 |
| white | -6 | 40 | 3.40 | 3.77 | 301 -> 272 | -9.7% +-0.8 |
| white | -3 | 40 | 2.58 | 2.55 | 396 -> 401 | +1.3% +-0.8 |
| white | 0 | 40 | 2.13 | 1.93 | 481 -> 530 | +10.0% +-0.8 |
| white | +3 | 40 | 1.79 | 1.59 | 573 -> 643 | +12.3% +-0.9 |
| white | +6 | 40 | 1.64 | 1.35 | 625 -> 757 | +21.1% +-0.7 |
| measured | -6 / 0 / +6 | 24 / 40 / 40 | 4.39 / 2.63 / 2.03 | 4.80 / 2.58 / 1.78 | 233 -> 213 / 389 -> 396 / 505 -> 576 | -8.4% +-1.3 / +1.8% +-2.9 / +13.9% +-2.5 |
| moderate | -6 / 0 / +6 | 24 / 40 / 40 | 4.58 / 2.52 / 1.84 | 5.15 / 2.44 / 1.58 | 224 -> 199 / 406 -> 420 / 556 -> 649 | -11.2% +-1.7 / +3.4% +-1.1 / +16.8% +-1.6 |
| disturbed | -6 / 0 / +6 | 24 / 40 / 40 | 4.58 / 2.52 / 1.86 | 5.31 / 2.52 / 1.62 | 224 -> 193 / 407 -> 406 / 551 -> 630 | -13.9% +-2.8 / -0.3% +-1.5 / +14.5% +-1.4 |
All read, none wrong. Verdict: WIN at +3 dB and above everywhere (+12 to +21%); in white noise also at 0 dB (+10%);
on fading at 0 dB a wash (0 to +3%); LOSS below -3 dB (8-18%). The paper said +13 / +17 / +25% at 0 / +3 / +6 dB for a search
of this size; white noise delivers about three quarters of that, fading at 0 dB almost none (in its fades the signal is
a -6 dB signal, where the ripple is lost power). Each second of dense stream costs a -6 dB listener 0.09-0.14 s and a
-12 dB listener 0.18 s.

## 00:38  calc  dense opening: what does NOT help on fading at 0 dB, and what a dense second costs at -12 dB (tuning seeds)
`limit/dense/tune4.sh` .. `tune6.sh` -> `tune.jsonl`. Seed0 1000. Fading at 0 dB, 24 trials a cell, airtime s on measured /
disturbed (8 phases 2.62 / 2.56; g22 2.53 / 2.54):
- `k22`, receiver knows the filter: 2.67 / 2.60 (5% and 2% behind g22). LOSS.
- `k22w`, known filter and 4096 histories: 2.68 / 2.56. LOSS: a wider search does nothing where echoes meet the filter.
- `g24`, 24 samples a symbol (333/s), gentler filter, ripple 0.63 dB (white 3.76 / 2.01 / 1.40 at -6 / 0 / +6 dB): 2.58 / 2.46.
  `k24`, the same with a known filter (white 3.64 / 1.99 / 1.40): 2.65 / 2.47. No better; and the gentler ripple does not
  mend the -6 dB loss (3.76 against g22's 3.77), so that loss is the filter's memory on a bit-at-a-time reading, not lost power.
White noise at -12 dB, 12 trials: 8 phases 8.49 s, g22 10.14 (-16%), k22 9.93 (-15%): knowing the filter helps a weak
listener by 2%, no more.

## 00:40  nonbin  a code over 64-, 256-, 512-, 1024-valued symbols, alone, on one-bit symbols in white noise (the setting of `limit/code/bpsk.py`)
`limit/nonbin/nb.py` (the code and its decoder), `limit/nonbin/awgn.py ES/N0 TRIALS p=6|8|9|10 [coef=random] [seed0=]` (the trial; run from `limit/nonbin` with
`uv run --with numba --with numpy --with scipy python`). Construction: every code symbol in 2 checks, every check on 3 (rate 1/3; 175 message symbols of 6 bits,
525 code symbols, 350 checks; 131 / 393 / 262 for 8 bits), graph grown edge by edge to keep loops long (shortest loop 20 for 64 values, 18 for the others),
check weights picked so each check's own small code has the greatest least weight (or random: no measurable difference, 0.882 against 0.886, 40 trials), lower
rates by sending each code symbol again times a field element (chosen so the copies of a symbol, read as a small binary code, keep the greatest least weight).
Decoder: belief propagation check by check, Hadamard transform at the checks, at most 100 rounds (400 rounds: no gain, 0.888 against 0.886 and 0.848 against 0.847).
Same k = 1048, same schedule (from 0.97 of the limit in 2% steps, decoder from scratch each time), 40 trials a cell. Share of the limit in mean airtime:
| Es/N0 | rate reached | turbo today (repeats) | turbo, rate-1/11 set (g11) | 64 values | 256 values | 512 values | 1024 values |
| -4.5 dB | 0.35 | 0.910 | 0.910 | 0.912 | 0.925 | (running) | (running) |
| -7 dB | 0.21 | 0.889 | 0.887 | 0.874 | 0.889 | (running) | (running) |
| -9 dB | 0.14 | 0.838 | 0.883 | 0.847 | 0.886 | 0.902 | 0.915, and 0.921 on fresh seeds |
| -11 dB | 0.09 | 0.812 | 0.864 | 0.838 | 0.877 | 0.893 | (running) |
(turbo at -4.5 and -7 dB run here with `bpsk.py`, 40 trials; -9 and -11 from the code track's entry at 22:22. Standard errors about 0.006.) At the 50% point the new
code's shares are within 0.01 of its mean-airtime shares. No wrong word ever passed all checks. Work: 0.5-0.9 s a trial for 64 values, 2 s for 256, 6 s for 1024.
Verdict: with 64 values the new code does NOT beat the turbo code with real parity (a tie at rate 0.35, 1.5-4% worse below); with 256 it ties it (+0 to +1.5%);
the gain grows with the symbol: 512 values +2 to +3.5%, 1024 values +4% at rate 0.14. So on one-bit symbols the code alone is worth a few percent, and only with
symbols of 9-10 bits. The reason to want it is the other loss (the search and the code talking in whole symbols): next entry.
## 00:40  final  the turn to 2 phases in the merged modem: 4.5 s adopted instead of 3.5 s (40 paired trials a cell, seeds 2000-2039)
Airtime at 3.5 s / 4.5 s / `8hs2-patient`: white -12 dB 7.67 / 7.67 / 8.62; disturbed -12 10.58 / 10.69 / 12.10; moderate -12 9.84 / 10.07 / 11.13; measured -12 10.06 / 10.19 / 11.91; moderate -6 4.55 / 4.46 / 4.46.
4.5 s gives up 1-2% on fading at -12 dB and removes the 2% loss at moderate -6 dB. Chosen for "nowhere worse than patient"; it was picked on these seeds. `final35` keeps the earlier turn.
The gains add: at white -12 dB against patient, weak loop with rule and parity -4% (`joined`, 8.28 s), with the 2-phase part -11%.


## 00:41  iterate  round 2 verdict cells for the weak-signal loop alone (auto25 settings; run under the name `iterate.fixed:best` until 00:38)
`limit/iterate/verdict.sh iterate.fixed:best "channel snr trials [since]" ...` (= `limit/bench.py --seed0 2000 --jobs 1`), paired seed by seed by `limit/iterate/pair3.py`
(ddata environment) with `8hs2-patient` (baseline.jsonl; budget's `run.jsonl` "patient"; my own runs for white noise -9 and -3 dB) and with budget's true-path
receiver (`run.jsonl` "known", seeds 2000-2023). White noise -15 and -12 dB are the round-1 runs (`auto`, `auto25`: same settings there); white noise -9 dB rerun
gave the round-1 figure exactly (5.04 s). Mean airtime; "saved" = percent of the other receiver's airtime, +- paired standard error; all trials read.
| cell | signals | this | patient | saved against patient | true path (24 signals) | behind the true path |
| white -15 | 20 | 14.80 s | 15.84 s | +6.6 +-0.9% | not run by budget | |
| white -12 | 20 | 8.14 | 8.53 | +4.5 +-0.7% | 7.77 | 4.8 +-1.0% |
| white -9 | 20 | 5.04 | 5.05 | +0.3 +-0.3% | not run | |
| white -6 | 20 | 3.41 | 3.41 | 0.0% | 3.27 | 4.3% |
| white -3 | 20 | 2.59 (patient's own figure; identical runs) | 2.59 | 0.0% | not run | |
| white 0 | 20 | 2.14 | 2.14 | 0.0% | 2.09 | 2.2% |
| measured -12 | 40 | 11.10 | 11.91 | +6.9 +-1.2% | 9.07 | 13.7 +-3.2% |
| measured -6 | 40 | 4.41 | 4.42 | +0.3 +-0.5% | 4.00 | 9.2% |
| measured 0 | 40 | 2.66 | 2.63 | -1.1 +-1.1% | 2.48 | 7.0% |
| moderate -12 | 40 | 10.43 | 11.13 | +6.2 +-1.2% | 9.17 | 13.6 +-2.2% |
| moderate -6 | 40 | 4.48 | 4.46 | -0.5 +-0.3% | 4.23 | 9.3% |
| moderate 0 | 40 | 2.52 | 2.52 | 0.0% | 2.50 | 4.4% |
| disturbed -12 | 40 | 11.30 | 12.10 | +6.6 +-0.9% | 9.21 | 21.8 +-2.1% |
| disturbed -6 | 40 | 4.66 | 4.67 | +0.1 +-0.4% | 3.92 | 16.5% |
| disturbed 0 | 40 | 2.52 | 2.52 | 0.0% | 2.38 | about 6% |
("behind the true path" compares the same 24 signals, so its "this" figure differs slightly from the 40-signal mean; white -3 dB for this receiver was not
run separately when this was written: no try there is weak.)
Verdict: +4.5 to +6.9% over patient in every -15 / -12 dB cell, level above; but slower than patient in two cells (measured 0 dB, moderate -6 dB), where some
tries on faded signals count as weak and the weak-signal loop reads a try later than the as-built loop would. That breaks "never worse", so `best` was changed
(next entry). It closes a third of the true-path gap at -12 dB (half on white noise) and none of it above.

## 00:47  calc  4 phases through the same filter: better than today's 8 phases from -6 to 0 dB on every channel
Tried because the paper (23:57 entry) gave it the best one-pass reading between -6 and 0 dB. `dense.modems:g22p4` = 4
phases, today's pulse, 22 samples a symbol (363.6 symbols/s), the same 45-tap low-pass; receiver untouched, 64 histories
(8 times fewer than today). Width 485 / 484 / 486 Hz by density, 391 Hz by total power; peak over mean 0.88 dB on the bench.
First look, tuning seeds (`tune7.sh`): white 3.37 / 1.98 / 1.77 s at -6 / 0 / +6 dB (8 phases 3.40 / 2.17 / 1.67), measured and
disturbed at 0 dB 2.47 / 2.40 (2.62 / 2.56). Fresh seeds, seed0 2000, dense throughout, against `8hs2-patient` on the same
trials (`final4_a.sh`, `final4_b.sh` -> `limit/dense/final.jsonl`, `plan2.py`), change in rate with paired standard error:
| channel | -12 dB | -9 | -6 | -3 | 0 | +3 | +6 |
| white (24 trials at -12, -9; 40 above) | -6.1% +-1.6 | -4.2% +-1.1 | +1.3% +-0.9 | +6.6% +-0.7 | +7.4% +-1.0 | -0.2% +-0.5 | -7.7% +-0.3 |
| measured (24 / 40 / 40) | | | +1.6% +-1.4 | | +7.1% +-2.1 | | +3.7% +-3.1 |
| moderate | | | +0.4% +-1.4 | | +4.3% +-1.0 | | -3.7% +-1.0 |
| disturbed | | | +2.8% +-1.4 | | +5.4% +-0.8 | | -0.8% +-1.1 |
Airtimes, 8 phases -> 4 filtered: white 8.65 -> 9.20, 5.09 -> 5.31, 3.40 -> 3.36, 2.58 -> 2.43, 2.13 -> 1.98, 1.79 -> 1.79,
1.64 -> 1.77 s; at 0 dB measured 2.63 -> 2.46, moderate 2.52 -> 2.42, disturbed 2.52 -> 2.39. All read, none wrong.
Verdict: WIN from -6 to 0 dB on every channel, the only shape tried that gains at 0 dB on fading; level at +3 dB; LOSS
at +6 dB in white noise (its first possible try is at 1.77 s) and below -8 dB. A better body for the stream than today's
8 phases, with the 8-phase filtered shape in front for strong listeners and 2 phases behind for weak ones.

## 00:48  calc  the stream this points to, reckoned from the measured airtimes (no join loss)
`limit/dense/plan.py`, `plan2.py`: trial by trial, a stream of part A for T seconds then part B takes
T + b * (1 - T / a) s where a, b are that trial's airtimes on A throughout and B throughout (or a, if a < T).
8 phases filtered for 1.2 s, then 4 phases filtered, against today's 8 phases throughout: white +17.2 / +9.1 / +9.1 /
+4.1 / -2.4 / -7.6% at +6 / +3 / 0 / -3 / -6 / -12 dB; measured +15.7 / +6.9 / -1.2% at +6 / 0 / -6 dB; moderate +12.9 / +4.9 /
-2.5%; disturbed +11.2 / +3.2 / -1.1%. With 1.4 s: +21% at +6 dB white, half a point more lost at -6 dB. In front of
TODAY's 8 phases instead, 1.4 s gives +21 / +11 / +7% at +6 / +3 / 0 dB white, +13 to +15% at +6 dB and 0 to +3% at 0 dB on
fading, -3 to -4% at -6 and -12 dB. Recommended: 8 filtered to 1.2 s, 4 filtered to about 3.7 s, then 2 phases (`2rc3`);
up to 3.7 s it is one carrier, one filter, one symbol rate, one receiver sample rate (727 Hz). Not measured: any join.
Write-up: `limit/dense/RESULTS.md`; what differs from `explore/cpm.py`: `limit/dense/CHANGES.md` (for the shapes
recommended, nothing: a `KINDS` line each and a filter on the sent samples).

## 00:58  iterate  round 2 deliverable `iterate.fixed:best` (both loops on a weak try): never later than patient on any signal; verdict cells
`limit/iterate/both.py`, described in `limit/iterate/CHANGES.md`. On a weak try (first soft bits claim under 0.25 bit each) the loop as built runs first; if it
does not read, the weak-signal loop of the last entry runs from the same start. Strong tries run as built. So it reads every try patient reads (the first run IS
patient's) and every try the weak-signal loop alone reads: airtime never longer than either, signal by signal, by construction.
`limit/iterate/verdict.sh iterate.both:best "channel snr trials [since]" ...`, seeds 2000-, paired by `pair3.py`. Cells marked * were NOT rerun with both loops (no
time: 25 minutes each); they carry the weak-loop-alone runs of the last entry, which bound `best` from above signal by signal. All trials read, none wrong.
| cell | signals | best | patient | saved against patient | behind the true path (24 signals, budget) |
| white -15 | 20 | 14.80 s | 15.84 s | +6.6 +-0.9% | not run by budget |
| white -12 | 20 | 8.12 | 8.53 | +4.8 +-0.6% | 4.5 +-0.9% |
| white -9 | 20 | 5.04 | 5.05 | +0.3 +-0.3% | not run |
| white -6 | 20 | 3.41 | 3.41 | 0.0% | 4.3 +-0.9% |
| white -3 | 20 | 2.59 | 2.59 | 0.0% | not run |
| white 0 | 20 | 2.14 | 2.14 | 0.0% | 2.2 +-0.6% |
| measured -12 * | 40 | 11.10 | 11.91 | +6.9 +-1.2% | 13.7 +-3.2% |
| measured -6 | 40 | 4.40 | 4.42 | +0.6 +-0.4% | 9.2 +-2.2% |
| measured 0 | 40 | 2.63 | 2.63 | 0.0% | 7.0 +-2.2% |
| moderate -12 * | 40 | 10.43 | 11.13 | +6.2 +-1.2% | 13.6 +-2.2% |
| moderate -6 | 40 | 4.46 | 4.46 | 0.0% | 8.4 +-2.7% |
| moderate 0 | 40 | 2.52 | 2.52 | 0.0% | 4.4 +-1.0% |
| disturbed -12 * | 40 | 11.30 | 12.10 | +6.6 +-0.9% | 21.8 +-2.1% |
| disturbed -6 * | 40 | 4.66 | 4.67 | +0.1 +-0.4% | 16.5 +-2.4% |
| disturbed 0 | 40 | 2.52 | 2.52 | 0.0% | 6.0 +-1.2% |
(disturbed -6 dB with both loops was still running when this was written; the figure is the weak loop alone. The 00:41 entry's "about 6%" for disturbed 0 dB is 6.0%.)
The two cells where the weak loop alone was slower than patient are level now (measured 0 dB 2.66 -> 2.63 s; moderate -6 dB 4.48 -> 4.46 s).
Work: a weak try that fails costs patient's work plus the weak loop's; e.g. white -12 dB 11 s a signal against 8 s for the weak loop alone and 4 s patient.
Verdict: the deliverable holds: no cell worse than patient, +4.8 to +6.9% in every -15 / -12 dB cell. Against the true path it closes half the gap on white noise
at -12 dB and a third on fading at -12 dB, and nothing from -9 dB up, where the gap is 2-4% on white noise and 4-17% on fading. Five attempts on that
(leave-one-interval-out refit, repeated first look, trust, scaling, stretch-by-stretch switch) lost or moved under 1.3%.
Stretch-by-stretch switch (`limit/iterate/local.py`, `iterate.local:best2`), tuning seeds 1000-1011, 12 signals: disturbed -6 dB 4.56 s against 4.62 s for auto25,
moderate -6 dB 4.48 against 4.50. Inconclusive; not in `best`.
## 00:57  final  first full grid of the merged modem: nowhere worse than patient (40 paired trials a cell, seeds 2000-2039, `limit/final/GRID.md`)
Airtime against `8hs2-patient`: white -15 / -12 / -9 / -6 / -3 / 0 dB: -14.8 / -11.0 / -0.9 / -1.7 / -0.7 / -0.5%; -12 dB fading: measured -14.5, moderate -9.5, disturbed -11.7, quiet -9.9%; -6 dB: -1.5 / 0.0 / -1.7 / -2.2%;
0 dB: -0.3 / -0.4 / -1.0 / +0.4% (one trial of 40). Against today as built: -23% at white -15, -12 to -22% on fading at -12. All read, none wrong.

## 00:57  final  4 filtered phases (dense track's g22p4) in place of the 8 in front of the 2 phases: +8% at 0 dB, -6% at -12 (tuning seeds 1000-1015, 16 trials a cell, white noise)
`final.modem:four` (turn at 4.5 s), `four35` (3.5 s); 2 phases at 363.6 symbols/s so that one receiver rate serves both; filter on the first part only. final / four / four35: -12 dB 7.72 / 8.30 / 8.18 s; -6 dB 3.35 / 3.32 / 3.31; 0 dB 2.14 / 1.99 / 1.99.
It works in one receiver with no change to it. A gain at 0 dB bought at -12 dB; an earlier turn (2.7 s) is being tried.


## 00:59  calc  the first two parts as a REAL stream: 8 phases filtered until 1.2 s, then 4 phases filtered
`dense.modems:s84_12` = the `splice` track's `limit/splice/cpms.py`, untouched, with two kinds added at run time
(`8hs22`, `4hs22`; known run for 4 phases 0 3 1 1 1), plan `(("8hs22", 1.2), ("4hs22", None))`, and the 45-tap filter over the
whole sent stream. One part each (`s8`, `s4`) reproduces `g22` and `g22p4` trial by trial. `limit/dense/stream_a.sh`,
`stream_b.sh` -> `final.jsonl`; `plan3.py`. Seed0 2000, against `8hs2-patient` on the same trials, all read, none wrong;
in brackets what `plan2.py` reckoned with joins that cost nothing:
| channel | -12 dB | -6 | -3 | 0 | +3 | +6 |
| white (24 trials at -12, 40 above) | -12.6% +-1.7 (-7.6) | -5.1% +-0.7 (-2.4) | +3.4% +-0.8 (+4.1) | +8.7% +-1.0 (+9.1) | +7.9% +-0.7 (+9.1) | +16.7% +-0.9 (+17.2) |
| measured (24 / 40 / 40) | | -1.3% +-1.2 (-1.2) | | +6.8% +-2.4 (+6.9) | | +15.5% +-3.0 (+15.7) |
| moderate | | -7.0% +-1.7 (-2.5) | | +4.1% +-1.1 (+4.9) | | +11.8% +-1.9 (+12.9) |
| disturbed | | -7.2% +-3.0 (-1.1) | | +0.4% +-1.5 (+3.2) | | +11.4% +-1.2 (+11.2) |
Airtimes, 8 phases -> stream: white 8.65 -> 9.89, 3.40 -> 3.58, 2.58 -> 2.50, 2.13 -> 1.96, 1.79 -> 1.66, 1.64 -> 1.40 s.
Verdict: WIN from -3 dB up, as reckoned to within a point (disturbed at 0 dB 3 points short): the 8 -> 4 join inside
one filtered carrier costs nothing there. LOSS below -3 dB, and 3-6 points worse than reckoned in white noise and on
moderate and disturbed fading: the 8-phase opening costs weak listeners more than its steady pace says. So the opening
is a real trade (+17% at +6 dB for -5% at -6 dB); without it, 4 phases filtered from the start loses nothing down to
-6 dB and gains 7% at -3 and 0 dB. Not built: the turn to 2 phases behind it.

## 01:00  iterate  last verdict cell and a correction on work
Disturbed -6 dB with both loops (40 signals, seeds 2000-2039): 4.65 s against 4.67 s patient (the weak loop alone gave 4.66 s). So every -6 and 0 dB cell and
every white-noise cell in the 00:58 table is now a both-loops run; only the three -12 dB fading cells carry the weak-loop-alone bound.
Correction to the 00:58 entry's work figure: measured work per signal for `best` is 17 s at white -15 dB (weak loop alone 13, patient 7), 10 s at white -12 dB
(8, 4), 8 s at measured -6 dB and 6 s at moderate -6 dB (patient 3.4 and 2.3), and patient's own from -9 dB up on white noise and at 0 dB on fading.
No process of this track is left running.

## 01:04  nonbin  the 64-valued code on the 8-phase model, search and code talking in whole symbols: +8 to +9% over the looped turbo code at -15 to -9 dB, a tie at -6 dB
`limit/nonbin/sim2.py SNR 40 41 nb 8 30 2 quiet` against `... turbo 8 30 g11 quiet` (same procedure as `limit/iterate/sim.py`: known steady path, white noise, no known
symbols, 1048 message bits, prefixes growing 4% a step; 40 messages a cell, seed 41, not used for tuning; the turbo code looped 10 x (search, 3 rounds) as in the receiver).
A field symbol = two consecutive 8-phase symbols naming absolute phases (three for 512 values). The search runs on a trellis of groups (`bcjr_group`): it takes a prior on
each group's 64 values and returns a likelihood for each of the 64, its own prior left out; the code's copies of a symbol fold into one likelihood; 30 x (search, 4 rounds).
Bits per data symbol (share of what the signal carries as a whole):
| SNR | whole | turbo, today's repeats | turbo, rate-1/11 set (g11) | 64 values | gain over g11 |
| -15 dB | 0.429 | 0.335 (78.1%) | 0.349 (81.3%) | 0.378 (88.2%) | +8.3% |
| -12 dB | 0.735 | 0.596 (81.1%) | 0.600 (81.6%) | 0.651 (88.5%) | +8.5% |
| -9 dB | 1.149 | 0.959 (83.4%) | 0.959 (83.4%) | 1.048 (91.2%) | +9.3% |
| -6 dB | 1.602 | 1.415 (88.3%) | 1.415 (88.3%) | 1.415 (88.3%) | 0 (the rate-1/3 graph with a random 30% of its symbols not yet sent) |
512 values (three symbols) at -12 dB: 0.651, the same (40 messages). Schedules 60 x 2 rounds and 20 x 10 rounds: the same (tuning seed 900, 12 messages).
The search as the receiver has it today (priors and likelihoods of single symbols; a group's likelihood = the product, the code's answer = the marginals; `exch=sym`):
0.626 against 0.642 at -12 dB and 0.356 against 0.360 at -15 dB (tuning seed 900, 12 messages): 1-2.5% less than the group trellis, so most of the gain needs no new search.
Verdict on the model: win at -15 to -9 dB. The turbo code looped stays at 81-83% of the whole 8-phase signal there; whole-symbol exchange reaches 88-91%.

## 01:05  nonbin  the same code in the real receiver, 8 phases throughout, white noise at -12 dB: a tie (first port)
`limit/nonbin/rx.py` (class `NbCpm`: `limit/code/lowcode.py:Cpm.attempt` with the code swapped; pairs of data symbols, per-symbol likelihoods multiplied, marginals fed back,
weak-signal loop under 0.25 claimed bit as in `auto25`, checksum as judge), factories in `limit/nonbin/modems.py`. Benchmark, white noise, -12 dB, seed0 900, no give-up
rule in either, 2.5% steps, 12 paired trials: turbo with the rate-1/11 set and the weak-signal loop (`turbo_f`) 7.92 s +-0.10; 64-valued code same loop (`nb64_f`) 7.89 s
+-0.12; with 12 decoder rounds a pass instead of 4 (`nb64_r`) 7.86 s; never the weak-signal loop, 30 passes (`nb64_p`) 7.74 s +-0.10 (-2.3%, 5 shorter, 3 longer, 4 equal).
5% steps, 8 trials: 7.98 against 8.08 s; scaling the likelihoods by the checks or not: 7.98 against 7.93 s. Work per trial 17-26 s against 29 s for the turbo code.
Verdict: no gain worth the name in the receiver as built (-0.4 to -2.3%, within the noise of 12 trials), where the model promised 6-8%. The receiver reaches 95% of the
model's figure with the turbo code and 90% with the new one: what stops the loop there is not the code (the iterate track's finding on the path fit, again).
## 01:09  final  three more variants on the tuning seeds (1000-1015, 16 trials a cell): none adopted into `final`
Airtime, final beside each. 4 phases at 267 symbols/s between the 8 and the 2, 2.7 to 4.5 s (`mid`): white -6 / -9 / -12 dB 3.39 / 5.08 / 7.74 s (final 3.35 / not run / 7.72), moderate -6 / -12 4.67 / 10.21 (4.56 / 10.41). Nothing.
iterate's two loops one after the other on weak tries (`final_twice`, `iterate.fixed:best`): white -12 7.69 (7.72), moderate -12 10.35 (10.41). Under 1%, for about twice the work.
4 filtered phases to 2.7 s only (`four27`): 0 / -3 / -6 / -12 dB 1.99 / 2.43 / 3.50 / 7.99 s (2.14 / 2.60 / 3.35 / 7.72): the turn comes too early for -6 dB. `four35` is the better trade and gets the full grid.


## 01:16  calc  round 3: the turn to 2 phases behind the filtered parts, on the integrator's machinery
`limit/dense/stream3.py`: `Plan` subclasses `limit/final/modem.py:Modem` (imported, untouched) so that the 45-tap filter
covers every leading filtered part (8 phases, then 4 phases) and hands over to unfiltered samples at the first
unfiltered part. Receiver in every run: the integrator's (new give-up rule, 16 passes, skipping, weak-signal loop, g11).
- The receiver's rate: the machinery allows one rate for the whole stream, so the 2 phases go at 22 samples a symbol
  too (`2rc3s`, 363.6 symbols/s, 438 Hz by density, 367 Hz by total power), as the integrator already had it. Settled.
- The filter at the turn: two ways tried on the tuning seeds (seed0 1000, 16 trials, white noise, -12 dB; `t3.sh` ->
  `limit/dense/tune3.jsonl`). Hand over to unfiltered 2 phases within two known symbols (`a35`, = `final.modem:four35`,
  same airtimes): 8.18 s. Keep the filter on through the 2 phases so the fitted path never changes (`a35f`): 8.75 s.
  LOSS for filtering the 2 phases (7%); the hand-over stays. (8hs2-patient 8.49 s; the bar `final` 7.72 s.)
- The joins as sent (`join.py`, `partwidth.py`, 300 messages, 0.512 s windows): 8 -> 4 phases 509 / 401 Hz, turn to 2
  phases 481 / 383 Hz, by density / total power; no peak above the stream's; envelope never under 0.70 at the turn.
  Caution: the 8-phase filtered part reads 510 Hz by density in the frames' first half second (today's 8hs2 495-502 by
  the same short-window measure), 485 / 496 / 498 Hz over a long random run.
- First looks at plans, same seeds, white noise, 16 trials (paired with 12-16 of 8hs2-patient, so +-3 points):
  8 filtered 0.6 / 0.9 / 1.2 s, then 4 filtered to 3.5 s, then 2 phases: +6 dB +6 / +14 / +20%; -6 dB -1 / -4 / +1%;
  0.9 s: -12 dB +4%, disturbed -6 dB -8%. 4 filtered to 3.5 s then 2 phases: -12 / -6 / +6 dB +3 / +2 / -6%.
  Too few trials to tune finely: 0.6 s was taken for the opening because the -6 dB fading cells are the ones the
  3% limit bites on (round 2: -7% there with 1.2 s), and 4.5 s for the turn to keep -6 dB fading listeners out of
  the 2 phases (the integrator's `four35` lost 3% on moderate at -6 dB).

## 01:20  nonbin  the 2-phase signal at 400 symbols/s on the model: the looped turbo code is already at 90%; the new code adds 2% with 9-10 bit symbols, loses 3% with 6
`limit/nonbin/sim2.py -15 40 41 turbo 2 20 g11 quiet` against `... nb 2 20 G quiet` (G two-phase symbols to a field symbol; group trellis; 40 messages, seed 41). -15 dB,
bits per data symbol (share of the whole-signal figure 0.273): turbo with the rate-1/11 set 0.244 (89.7%); 64 values 0.238 (87.2%), the same with single-symbol exchange
(0.237); 512 values 0.249 (91.2%); 1024 values 0.249 (91.5%). Verdict: on 2 phases there is no bit-at-a-time loss to recover and the looped turbo code leaves only the
code's own gap, of which the new code takes about 2 points, at 6-10 times the decoder work. Not worth it for the 2-phase part alone. (-12 dB not run.)

## 01:21  nonbin  why the first port tied: the weak-signal loop never started, and the new code needs more passes (one signal, pass by pass)
`limit/nonbin/diag.py -12 7.4 901` (one reception cut at 7.4 s, -12 dB): the search's likelihoods claim twice what they hold at the first look (the checks put the best
power at 0.5-0.6; `rx.check_ll`), and my test for "weak" looked at the unscaled claim (0.33 a bit, over the 0.25 bar), so the port ran the plain loop: the share of code
symbols right crept 0.31 -> 0.87 over 30 passes and stuck. With the test on the scaled claim (0.18), the weak-signal loop (path refitted from what the code says only,
feedback to the power 0.8) reads this signal at pass 23; capped at 20 passes it does not; with feedback at full strength it does not (40 passes); the turbo code does not
(stuck at 0.30 of the message from pass 9). Steady-path cheat (fitted path replaced by its average over the signal, `modems:_steady`, diagnostic only), 12 paired trials,
seed0 900, old port: turbo 7.71 s +-0.10, new code 7.58 s +-0.08 (-1.7%): knowing the path is steady is worth 2.7% to the turbo receiver and 3.9% to the new one.

## 01:24  iterate  round 3: what the first soft bits hold, part by part, on the integrator's spliced stream; and what moves it
Snapshot of `limit/final` (00:57) in `limit/iterate/fsnap/`; receiver changes in `limit/iterate/path.py` (class `Path`). `limit/iterate/look.py CHANNEL SNR AIRTIME 6 1000 variant...`:
true information per sent bit at the first decode (best single scaling per part), 6 signals a cell made as the benchmark makes them, tuning seeds 1000-1005.
8-phase part / 2-phase part, at -12 dB:
| looks before the first decode | white, 8 s | moderate, 9.5 s | disturbed, 9.5 s |
| as `final` (known symbols once, two refinements from half-trusted guesses) | 0.153 / 0.377 | 0.103 / 0.167 | 0.097 / 0.197 |
| true symbols given to the fit (not a fair ceiling: budget, 23:17) | 0.196 / 0.478 | 0.163 / 0.273 | 0.166 / 0.336 |
| known-symbols fit three times, no refinements (budget's kno3) | 0.165 / 0.416 | 0.126 / 0.204 | 0.111 / 0.219 |
| + six refinements from guesses, 2-phase guesses trusted in full | | 0.113 / 0.194 | |
| + equations from the 2-phase samples times themselves and their neighbours 1, 2 samples on (`nda`) | 0.167 / 0.434 (with modes) | 0.126 / 0.213 | 0.113 / 0.247 (with modes) |
| + path fitted as patterns across the five copies, learned from the fit (`modes`), no nda | 0.162 / 0.417 | 0.124 / 0.200 | 0.113 / 0.226 |
| kno3 with the fading rates the fit expects x 0.15 / x 0.3 / x 1 / x 2.5 / x 4 | 0.177, 0.175, 0.165, 0.162, 0.159 (8-phase) | 0.063, 0.096, 0.126, 0.123, 0.121 | 0.031, 0.050, 0.111, 0.118, 0.118 |
Findings:
- The 2-phase part loses as much to the fitted path as the 8-phase part (39% against 36% on moderate). Refinements from guesses do not recover it, with any trust or count.
- The signal times itself: `limit/iterate/rho.py 2rc3` gives a mean of 0.39-0.54 at lag 0 and up to 0.61 at lag 1 (8 phases: 0.005). `prodcheck.py` confirms the model sample by
  sample (true signal squared on the model: 0.96-1.01). Used as extra equations in the fit it adds 4-13% to the 2-phase part's information. That is what the low strength allows:
  at -12 dB a sample's square is worth about 0.03-0.1 of a known sample, not the 0.5 of ideal two-phase keying, because the smooth pulse leaves a weak carrier in the square and
  each sample is taken before any matched filtering.
- Patterns across copies (a low-rank path): nothing. The fading rate the fit expects matters by +-7% at the two ends: white noise wants it 3-7 times slower, disturbed 2.5 times
  faster, moderate as built.
- `limit/iterate/cv.py`: fitting to every other known run and scoring the runs left out picks the right end reliably: white noise chooses x0.15 or x0.3 on 8 of 8 signals at -12 dB,
  moderate x1 (5 of 8), disturbed x1.6 or x2.5 (7 of 8); measured paths split (x1.6 four, x0.15 two, x0.6 two), as their fading rates do.

## 01:25  iterate  round 3: the same changes as airtime (small), tuning seeds 1000-1011, 12 signals a cell, -12 dB
`limit/iterate/tune3.sh 12 "awgn -12 5.0" final t_kno t_nda t_nda_s03 t_s03`, same for disturbed with x2.5.
| | final | kno3 | kno3 + nda | kno3 + nda + rate x0.3 (white) | kno3 + rate x0.3 |
| white -12 | 7.75 s | 7.85 | 7.72 | 7.63 | 7.66 |
| disturbed -12 | 11.15 s | 11.08 | 11.04 | (running, x2.5) | (running) |
Verdict so far: a 7-25% better first look buys 0.5-1.5% of airtime. The loop's later fits learn the same things; what they still lack is not in the first look.

## 01:27  nonbin  one stream for strong and weak listeners: a nested family (checks on 12 symbols split down to checks on 3), 8-phase model, +3 to -15 dB
The rate-1/3 graph with symbols simply left out is poor above rate 0.4 (0 dB: 1.828 bit/symbol against the turbo code's 2.253; -3 dB: 1.650 against 1.848). A graph
with more symbols per check is good near its own rate and poor away from it (checks on 7, rate 0.71: 2.281 at 0 dB but 1.707 at -3 dB; checks on 4, rate 0.5: 1.813
at -3 dB, 1.449 at -6 dB, 2.031 at 0 dB). Fix, in `nb.Code(..., base=12)`: grow the graph for checks on 12 symbols (35 checks, 210 symbols, rate 0.83), then split every
check in two by adding one new symbol (the partial sum) and repeat until every check is on 3 (350 checks, 525 symbols: the rate-1/3 code). A new symbol not yet sent has
a flat likelihood, and the decoder, always run on the finest graph, then sees exactly the coarser code. Stream: the 210 first, then the 35 symbols of the first split, the
70 of the second, the 70 of the third, the 140 of the last, then the multiplied repeats of everything. `limit/nonbin/sim2.py SNR 40 41 nb 8 30 2 base=12 quiet`,
40 messages a cell, seed 41, bits per data symbol (share of the whole signal), against the looped turbo code with the rate-1/11 set on the same procedure:
| SNR | turbo | nested, base 12 | gain | nested, base 7 | rate-1/3 graph alone |
| +6 dB | 2.884 (98.4%) | 2.770 (94.5%) | -4.0% | - | - |
| +3 dB | 2.631 (95.7%) | 2.615 (95.1%) | -0.6% | 2.507 | - |
| 0 dB | 2.253 (93.2%) | 2.279 (94.3%) | +1.2% | 2.270 | 1.828 |
| -3 dB | 1.848 (91.4%) | 1.858 (91.9%) | +0.5% | 1.868 | 1.650 |
| -6 dB | 1.415 (88.3%) | 1.448 (90.4%) | +2.3% | 1.450 | 1.415 |
| -9 dB | 0.959 (83.4%) | 1.039 (90.4%) | +8.3% | 1.056 | 1.048 |
| -12 dB | 0.600 (81.6%) | 0.643 (87.4%) | +7.2% | 0.651 | 0.651 |
| -15 dB | 0.349 (81.3%) | 0.375 (87.5%) | +7.4% | 0.372 | 0.378 |
The splits were made at random (shortest loop of the nested graph 12 against 20 for the graph grown directly); it costs about 1% at -12 dB. Verdict: win. One code,
one order: level with the turbo code from +3 to -3 dB, +2% at -6 dB, +7 to +8% from -9 dB down. Only above +3 dB (rates over 0.9) does it lose (4% at +6 dB); a
coarser first graph (checks on 16 or 37 symbols, rates 0.875, 0.95) is the obvious cure, not run.
## 01:26  final  `four35` (4 filtered phases to 3.5 s, then 2) on the full grid: the strong-signal alternative, not the default
Airtime against `8hs2-patient`, 40 paired trials: white -15 / -12 / -9 / -6 / -3 / 0 dB: -12.7 / -6.2 / +1.4 / -2.6 / -6.5 / -7.0% (`final`: -14.8 / -11.0 / -0.9 / -1.7 / -0.7 / -0.5); 0 dB fading: measured -6.8, moderate -4.4, disturbed -5.2, quiet +0.1%;
-6 dB: measured -0.9, moderate +3.3 +-1.5, disturbed +0.1, quiet -0.3%; -12 dB: measured -11.2, moderate -6.1, disturbed -10.5%. Peak over mean 0.09 dB over a send, about 0.9 dB inside the filtered part.
So: 4-7% better at 0 dB on all but quiet paths, 4-5% worse at -12 dB, and two cells worse than patient. `final` stays with the 8 phases in front; `four35` is there if 0 dB matters more.


## 01:34  calc  round 3: the 16 cells by the orchestrator's rule; the three-part stream wins by half a point
`limit/dense/g3.sh` -> `limit/dense/grid3.jsonl`; `grid3.py`, `fill3.py`. Seed0 2000, the integrator's receiver (new give-up
rule, 16 passes, skipping, weak-signal loop, parity g11), percent gain in bit/s against `8hs2-patient` on the same trials,
white noise / measured / moderate / disturbed. Rule: highest mean over the 16 cells, no cell under -3%.
| plan | -12 dB | -6 dB | 0 dB | +6 dB | mean | worst |
| bar `final.modem:final` (8 phases to 4.5 s, 2 phases at 400/s; +6 dB cells run here, the rest the integrator's) | +12.4 / +16.9 / +10.5 / +13.2 | +1.7 / +1.6 / 0.0 / +1.7 | +0.5 / +0.3 / +0.4 / +1.0 | +0.1 / 0.0 / +0.7 / +0.5 | +3.8% (s.e. 0.3) | 0.0% |
| `dense.stream3:b06_45` (8 filtered to 0.6 s, 4 filtered to 4.5 s, 2 phases; 40 trials, 24 at -12 dB) | +4.6 / +7.9 / +5.8 / +8.5 | 0.0 / +0.4 / -2.9 / -0.2 | +8.1 / +7.6 / +4.2 / +3.7 | +3.1 / +9.7 / +3.3 / +4.4 | +4.3% (s.e. 0.4) | -2.9% |
| `dense.stream3:a45` (4 filtered to 4.5 s, 2 phases; 24 trials) | +4.2 / +10.3 / +8.2 / +11.7 | +3.1 / +0.3 / +0.1 / +3.3 | +7.3 / +5.9 / +5.0 / +5.1 | -7.5 / +2.4 / -2.6 / +0.7 | +3.6% | -7.5% |
| `dense.stream3:b09_45` (opening 0.9 s; 24 trials, four cells) | | moderate -4.1, disturbed -6.6 | | white +10.4, moderate +8.8 | | -6.6% |
All trials read, none wrong. Verdict: by the rule `b06_45`, narrowly (the half point is one standard error). It is the
same total spent elsewhere: against the bar it gives up 6.5 points at -12 dB and 1.9 at -6 dB for 5.3 at 0 dB and 4.8
at +6 dB. `a45` and the 0.9 s opening break the 3% limit (at +6 dB white, and at -6 dB on fading). LOSS noted for the
weak end: with this receiver 2 phases throughout read in 7.58 s at 22 samples a symbol and 7.46 s at 20 (white, -12 dB,
24 trials), so the 2 phases and the join are not what costs; a second of the 4-phase filtered body is worth about a
tenth less than a second of today's 8 phases to a -12 dB listener.
Plan, widths, peaks and what the integrator must change: `limit/dense/STREAM.md`.

## 01:33  iterate  round 3: more tuning airtimes (seeds 1000-1011, 12 signals a cell): slower fading rate wins a little, faster loses, own soft bits lose, no-guess start loses
`tune3.sh 12 "CHANNEL SNR SINCE" NAME ...` (factories in `limit/iterate/path.py`; all are `final` with the path fit changed).
| cell | final | kno3 + nda | + fading rate x2.5 | rate x2.5 alone | + rate chosen per try (`t_adapt`) | no refinements from guesses (`t_m0`) | 2-phase symbols keep own soft bits in the refit (`t_own2`) |
| white -12 | 7.75 s | 7.72 | | | 7.63 (chose x0.15-0.3) | | |
| white -6 | 3.38 | | | | 3.34 | | |
| measured -12 | 9.58 | | | | 9.50 | | |
| disturbed -12 | 11.15 | 11.04 | 11.45 | 11.53 | | 11.33 | 12.30 |
Verdict: (1) expecting faster fading on `disturbed` gave a 7% better first look and a 3% WORSE airtime: the first look does not predict the airtime, the later refits
(from guesses) want the stiffer fit. So the per-try choice is limited to slower-than-built rates (x0.15, x0.3, x0.6, or as built). (2) Dropping the refinements from guesses
gives the best first look (+20%) and a worse airtime (+1.6%). (3) Letting 2-phase symbols keep their own soft bits in the refit: +10% airtime, as for 8 phases in round 1. Loss.
(4) What survives: known-symbols fit three times + squares of 2-phase samples + slower rate when the known runs say so: -0.8 to -1.5% airtime. Small win.
Unknown-path bound (`limit/iterate/noncoh.py`): with constant-power symbols, not knowing the path costs AT MOST sum over paths of integral log2(1 + rho S(f)) df:
moderate 16 / 23 / 30 bit/s at -12 / -6 / 0 dB (10 / 6.5 / 5% of what the signal carries with the path known), disturbed 26 / 39 / 53 bit/s (16 / 11 / 9%), quiet 5-8 bit/s.
The modem pays 12.7% in known symbols plus its gap to the true path: 23 / 20 / 16% on moderate, 28 / 25 / 18% on disturbed (round 2's gaps). So about half of what it pays is
the price of the path being unknown at all; the other 8-14 points are open in principle, but only to decoding and path-finding done jointly, which is what the loop attempts.

## 01:34  nonbin  recipe: the 64-valued code in the receiver (what `limit/nonbin/nb.py` and `rx.py` do, for whoever merges it)
Sender. Message + 24-bit checksum (1048 bits, 2 zero bits added) -> 175 symbols of 6 bits -> `nb.Code(1048, 6, base=12).encode`: 525 code symbols (the 175 message
symbols are among them; the rest = a fixed 350 x 175 matrix over the field of 64 times the message, field made with x^6 + x + 1). Order (`Code.stream`, from the seed
alone): the 210 symbols of the coarsest graph in random order, then the split symbols level by level (35, 70, 70, 140), then endless passes of all 525 in a new random
order, each multiplied by a field element chosen so that the copies of a symbol, as a small binary code, keep the greatest least weight. Each sent 6-bit unit = two
consecutive DATA symbols: top 3 bits name the first phase, low 3 bits the second (plain counting, no Gray), each then turned by a known pseudo-random number 0..7
(`NbCpm.symbols`; without the turn an empty message is a steady tone). On 2 phases a unit is six data symbols. Known symbols, pulse, everything else unchanged.
Receiver (`NbCpm.attempt`, a copy of `lowcode.Cpm.attempt`). The search is untouched: per data symbol it returns 8 likelihoods, prior left out. (1) undo the turn, take
logs, add the two symbols of a unit: 64 numbers per unit; (2) for each code symbol add the vectors of all its units heard so far, each permuted by its multiplier
(`nb.gather`); (3) raise to the power 0.3..1 that makes the checks most likely (`rx.check_ll`; replaces `honesty`, which needs the turbo halves); (4) belief propagation
on the finest graph, check by check, Hadamard transform at the checks, 4-8 rounds, messages kept from pass to pass (`nb.bp`); (5) all checks hold and the checksum
agrees: done; (6) else each unit's prior = its code symbol's posterior less the unit's own vector, permuted back (`sim2.spread`), then the two per-symbol marginals,
turned back: these are the search's priors; the path fit gets posterior = prior x likelihood, or in the weak-signal loop the prior alone, fed back to the power 0.8.
Weak-signal loop when the first SCALED likelihoods claim under 0.25 a bit; allow 40 passes in it (the new code climbs slowly but keeps climbing; 20 lose 3-4%).
Not ported: the give-up rule and the skipping of hopeless tries (their bars are in the turbo code's terms: use the claimed share and the share of checks that hold),
the padding trick, the Rust receiver. Work as built here: 35 s a trial against 29 s for the turbo receiver at -12 dB (the decoder itself is 1-2 ms a round).
Optional 1-2.5% more on the model: let the search take a prior on, and return a likelihood for, each PAIR (64 values) on a trellis of pairs (`sim2.bcjr_group`).

## 01:39  calc  round 4: the width of the 8-phase filtered opening by the project's ground rule: inside, as today's signal is
`uv run --with numba --with numpy --with scipy python limit/dense/opening.py 600`. 600 messages; from each the opening as
sent by `dense.stream3:b06_45` (0 - 0.619 s, 4950 samples) and the same piece of today's 8hs2, plus pieces of today's
signal from 2 s and 5 s on. Spectrum as `explore/compare.py:shape` takes it (Welch, Hann, 1024-sample segments at 8 kHz,
about 0 Hz), averaged over the pieces; 26 dB rule, by density / by total power (99.75%) / 99%; in brackets the range over
six separate sixths of the pieces.
| piece | 1024-sample segments (the project's) | 4096-sample segments |
| 8 phases filtered, the opening | 500 / 406 / 344 Hz [500 / 406] | 512 / 402 / 344 Hz [512 / 402-406] |
| today's 8hs2, the same piece | 500 / 406 / 328 Hz [500 / 391-406] | 500 / 387 / 316 Hz [500-512 / 387] |
| today's 8hs2, from 2 s on; from 5 s on | 500 / 391 / 312 Hz both | 504 and 500 / 387 Hz [500-520] |
| the opening with the filter's cut-off at 0.35 | 500 / 406 / 344 Hz | 512 / 398 / 340 Hz [508-512] |
Verdict: INSIDE by the project's own measure: 500 Hz by density and 406 Hz by total power, the same readings as today's
signal piece for piece. At four times finer resolution it reads 512 Hz by density where today's reads 500-504 (single
sixths of today's reach 512-520): 2% wider than today's signal, which itself sits on the line by that finer measure.
A narrower cut-off (0.35) does not change either reading. The caution of 01:16 stands down.
## 01:49  final  what each part is worth inside `final`, fresh signals, and tries twice as often
Leaving one out, 40 paired seeds 2000-2039, against `8hs2-patient`: white -12 dB: all -11.0%, without the weak-signal loop -8.9%, without the 2 phases -5.3%. White -15 dB: all -14.8%, without parity -12.7%.
Correction to 00:40 ("the gains add"): they add only in part. The weak loop alone gave 4.5% (iterate) and is worth about 2 points on top of the 2 phases.
Fresh signals (seeds 5000-5039, 40 pairs, used to choose nothing): white -12 -10.3% +-0.9 (37/0), disturbed -12 -9.9% +-1.1 (34/0), moderate -6 +1.0% +-0.6 (3/6): on that cell `final` may be up to 1-2% behind patient; "nowhere worse" holds on seeds 2000 only.
A try every 2.5% (`final_dense`): white -12 7.59 s against 7.67, disturbed -12 10.54 against 10.69: 1 to 1.5% for 1.6-2x the work. Left out.


## 01:52  nonbin  the nested 64-valued code in the real receiver, fresh seeds, white noise: -7% airtime at -12 dB, -4% at -9 dB, level at -6 and 0 dB
`limit/bench.py --modem nonbin.modems:nb12 --channel awgn --snr=S --trials 16 --jobs 1 --seed0 3000` against `nonbin.modems:turbo_f` (the turbo code with the rate-1/11
set and the weak-signal loop under 0.25, `lowcode.Cpm(variant="g11", rule=None, loops=16, weakfix=.25, step=1.025)`). Both: 8 phases throughout, today's known symbols,
no give-up rule, no skipping, tries every 2.5%. nb12 = `rx.NbCpm(g=2, base=12, rounds=8, loops=24, weakmost=40)`: the nested code, pairs of data symbols, the search
untouched (per-symbol likelihoods and priors), weak-signal loop judged on the scaled claim. Seeds 3000-3015, used for nothing else; 16 paired trials a cell.
| SNR | turbo | 64-valued nested | change | shorter / longer / equal | work a trial |
| 0 dB | 2.11 s +-0.02 | 2.13 s +-0.01 | +0.9% | within noise | 5 s / 5 s |
| -6 dB | 3.33 s +-0.03 | 3.36 s +-0.03 | +0.9% | within noise | 15 s / 18 s |
| -9 dB | 4.99 s +-0.07 | 4.80 s +-0.03 | -3.8% | | 19 s / 25 s |
| -12 dB | 8.01 s +-0.09 | 7.43 s +-0.08 | -7.2% | 15 / 1 / 0 | 27 s / 35 s |
(-15 dB and one fading cell: next entry.) Tuning seeds 900-911 at -12 dB before this: 7.52 s against 7.92 s (-5.1%, plain rate-1/3 graph). At -12 dB the new code's
receptions sit at 0.605 bit per data symbol, 94% of its own model figure; the turbo receiver's at 0.561, 93% of its model figure: the model's gain carries over once the
weak-signal loop is entered properly. Caveat: the new code is allowed 40 passes in the weak-signal loop where the turbo receiver has 20 (it stalls by pass 9 on the
signal looked at); its work a trial is 1.3 x. Verdict: win at -9 dB and below with 8 phases, nothing lost at -6 and 0 dB.

## 01:53  calc  round 4: four-part streams do not win the weak end back; the three-part plan stands
`limit/dense/stream3.py` (factories `c06_25_45`, `c06_30_45`, `f06_25_45`, `d25_45`), `g3.sh` -> `limit/dense/grid3.jsonl`,
`means4.py`. The integrator's receiver, seed0 2000, 24 trials a cell, percent gain in bit/s against `8hs2-patient` on the
same trials. One receiver rate per stream, so the unfiltered 8 phases of the middle part go at 33 samples a symbol
(`8hs33`, 242.4 symbols/s, constant power, 452 Hz). Reckoned beforehand from per-part paces: +4.5% at best, not the +5%
asked for; run all the same because it was the plan named.
| plan (first 24 trials of every cell for the first three) | mean of 16 | worst | -12 dB | -6 dB | 0 dB | +6 dB |
| bar `final.modem:final` | +3.6% | -0.3% | +12.9 | +0.6 | +0.6 | +0.3 |
| `b06_45` (8 filtered 0.6 s, 4 filtered 4.5 s, 2 phases) | +4.4% | -3.0% | +6.7 | -0.3 | +6.0 | +5.0 |
| `c06_25_45` (8 filtered 0.6 s, 4 filtered 2.5 s, 8 unfiltered 4.5 s, 2 phases) | +4.0% | -4.4% | +7.8 | -2.2 | +5.4 | +5.0 |
`c06_25_45` cell by cell (white / measured / moderate / disturbed): -12 dB +6.7 / +8.8 / +6.4 / +9.3; -6 dB +0.3 / -2.7 /
-4.4 / -1.9; 0 dB +9.7 / +6.6 / +2.6 / +2.8; +6 dB +4.1 / +6.6 / +3.3 / +6.1.
`c06_30_45` (second switch at 3.0 s), -6 dB only: -0.2 / -2.0 / -6.1 / -4.4. `f06_25_45` (unfiltered 4 phases at 33
samples in the middle): -12 dB +7.6 / +8.7 / +7.5 / +10.0; -6 dB -0.5 / -3.0 / -5.9 (disturbed not run).
`d25_45` (no 8-phase opening), white noise +6 dB: -7.5%, as 4 phases from the start (first possible try 1.77 s).
Second switch at 2.0 s not run. All trials read, none wrong.
Verdict: LOSS / no gain. The four-part stream returns 1 point at -12 dB, takes 2 at -6 dB and breaks the 3% limit on
moderate at -6 dB; nothing is more than a standard error (0.4) above `b06_45`, and `b06_45` itself is half a point above
the bar. `limit/dense/STREAM.md` keeps `b06_45`, with a note. The width caution is settled (01:39 entry): inside.
## 01:57  final  three-part stream merged as the plan of `final`; the old plan is now `final_weak`
8 phases filtered to 0.6 s, 4 phases filtered to 4.5 s, 2 phases (`limit/dense/STREAM.md`), switch `opening`. `same.py`: airtimes identical to `dense.stream3:b06_45` on 4 signals at moderate -6 and 4 at white +6 dB.
NAMES CHANGED: entries before this one that say `final` mean what is now `final_weak`. +6 dB added to the grid. Fresh seeds (5000-5039) running for both plans, because the rule's margin between them (+4.3 against +3.8%) is one standard error.


## 01:59  nonbin  the rest of the real-receiver verdict: -15 dB white noise (-8.6%, 6 trials), fading at -12 dB (-11%, 8 trials); and what was not run
Same two modems and seeds as the 01:52 entry. White noise -15 dB, 6 paired trials: turbo 14.01 s +-0.33, 64-valued nested 12.80 s +-0.32 (-8.6%; paired -1.21 s
+-0.41; 5 shorter, 1 longer; work 38 s against 45 s a trial). Paired differences for the other cells: -12 dB -0.59 s +-0.12 (15 shorter, 1 longer); -9 dB -0.19 s
+-0.07 (11 / 3 / 2 equal); -6 dB +0.03 s +-0.04 (6 / 6 / 4); 0 dB +0.01 s +-0.03 (6 / 9 / 1).
Fading, `--channel moderate --snr=-12 --trials 8 --seed0 3000`: turbo 10.96 s +-0.78 (51% of the path's limit), 64-valued nested 9.73 s +-0.72 (57%): -11%, shorter on
8 of 8 paths (by 0.3 to 2.8 s). Eight paths is thin; the direction is not in doubt. Verdict: win; it holds on a fading path.
Step 1 leftovers: 512 values on one-bit symbols at -7 and -4.5 dB: 0.898 and 0.915 (40 trials, seeds 60000+), completing that column (0.915 / 0.898 / 0.902 / 0.893
at rates 0.35 / 0.21 / 0.14 / 0.09). 1024 values at the other three levels and 4096 values: stopped to free the cores, NOT run.
Not run at all: the 2-phase model at -12 dB; the new code in the two-part stream (8 then 2 phases); the group trellis in the real receiver; the give-up rule and the
skipping with the new code; other fading channels; the nested graph with 512 values (K = 117 symbols: first graph with checks on 11, rate 0.82).
Where it leaves the plan: the new code and the turn to 2 phases cure the same loss (the 8-phase signal read a bit at a time). On the model at -15 dB, 8 phases with
the new code deliver 0.375 x 266.7 = 100 bit/s of data symbols, 2 phases with the turbo code 0.244 x 400 = 98, 2 phases with a 512-valued code 100. So with this code
the turn to 2 phases buys little, and without the turn the 2-phase width question disappears; with the turn kept, the code still helps every listener who finishes
inside or soon after the 8-phase opening (-12 to -9 dB).

## 01:59  referee  peak and width of the claimed stream: both constraints hold
`limit/referee/width.py` -> `limit/referee/out/width.txt`. Refereed on a pinned copy (`limit/referee/snap/`, taken 01:53): the claimed stream (8 phases to 4.42 s, then 2) is `final_weak`
since `final/modem.py` was edited at 01:52; `final` now names the filtered opening. 64 messages (60 random, 4 with extreme contents), 40 s each: envelope 1.000000 everywhere, join included; peak/average 0 dB.
Width by the project's rule, density / total (1024-sample segments): 8-phase part 500/391 Hz, 2-phase part 484/406, across the join 484/391; message cut at 5 / 20 / 40 s 500/391, 484/406, 484/406; `8hs2` measured the same way 500/391 throughout.
One message at a time: 1 of 64 reads 516 by density when cut at 5 s (`8hs2` 500 at most). Verdict: holds. The new `final`: 484/391 at 5 s, 438/375 at 40 s; peak/average 0.90 dB over its first 4.45 s, 0.09 dB over 40 s.

## 02:03  nonbin  fading at -6 dB: the new code loses nothing there either (-5%, 8 trials)
`--channel moderate --snr=-6 --trials 8 --seed0 3000`, same two modems: turbo 4.79 s +-0.40, 64-valued nested 4.55 s +-0.39 (-5.0%; paired -0.25 s; 6 shorter, 1 longer,
1 equal). Thin (8 paths). Files of this track: `limit/nonbin/nb.py` (code, encoder, decoder), `awgn.py` (code alone), `sim2.py` (model, group trellis), `rx.py`
(real receiver), `modems.py` (benchmark factories), `diag.py` (one reception pass by pass), results in `limit/nonbin/out/`.

## 02:10  iterate  round 3 verdict on the `final` of 00:57 (now the integrator's `final_weak`): never later, 0-2.7% sooner
`limit/iterate/path.py:best_weak` = `final_weak` + second try with three changes to the path fit (known-symbols fit three times; fading rate chosen per try from the known
runs, slower than built only; squares of the 2-phase samples as further equations). Described in `limit/iterate/CHANGES.md`. Every try is first made exactly as `final_weak`
makes it, so no signal can be read later. Snapshot check: `iterate.path:final` (then on the 00:57 code) reproduced the grid's moderate 0 dB cell, 40 signals, none differing.
`limit/iterate/verdict3.sh iterate.path:best "channel snr 40" ...` (run before the factory was renamed `best_weak`; rows named `iterate.path:best` in `out/v3.jsonl`), seeds
2000-2039, paired with `final.modem:final_weak` in `limit/final/out/grid.jsonl` by `limit/iterate/pair4.py weak` (ddata environment). True symbols: `truesym.py CHANNEL SNR 24 weak`
(final_weak with the true symbols given to its path fit; seeds 2000-2023; a kind ceiling). Mean airtime; saved = percent of final_weak's airtime +- paired standard error;
in brackets signals read sooner / later of 40.
| cell | final_weak | best_weak | saved | true symbols (24) | final_weak behind it | best_weak behind it |
| white -12 | 7.67 s | 7.53 s | 1.8 +-0.4% (15 / 0) | 7.24 s | 6.9% | 4.8% |
| white -6 | 3.34 | 3.30 | 1.2 +-0.3% (10 / 0) | 3.21 | 4.4% | 3.1% |
| white 0 | 2.12 | 2.10 | 0.7 +-0.3% (6 / 0) | not run | | |
| measured -12 | 10.19 | 10.04 | 1.4 +-0.6% (8 / 0) | 8.13 | 20.5% | 19.8% |
| measured -6 | 4.35 | 4.31 | 0.9 +-0.5% (5 / 0) | not run | | |
| measured 0 | 2.62 | 2.61 | 0.4 +-0.2% (4 / 0) | not run | | |
| moderate -12 | 10.07 | 9.80 | 2.7 +-0.7% (15 / 0) | 8.61 | 16.2% | 12.6% |
| moderate -6 | 4.46 | 4.40 | 1.3 +-0.7% (6 / 0) | 4.12 | 11.5% | 9.7% |
| moderate 0 | 2.51 | 2.51 | 0.2 +-0.1% (2 / 0) | not run | | |
| disturbed -12 | 10.69 | 10.46 | 2.1 +-0.6% (12 / 0) | 8.51 | 23.6% | 21.0% |
| disturbed -6 | 4.59 | 4.56 | 0.7 +-0.3% (4 / 0) | not run | | |
| disturbed 0 | 2.49 | 2.49 | 0.0% (0 / 0) | not run | | |
Work per signal: 9 s against 3.3 s on white -12 dB, 11 s against 4.9 s on moderate -12 dB, 5-6 s against 2.6-3 s at -6 dB (every failed try is made twice).
Verdict: a small win in every cell but one, none later. The true-symbols receiver stays 20-24% ahead on measured and disturbed at -12 dB: these changes close a tenth of that.
At 01:52 the integrator replaced `final` by a different stream (filtered 8-phase opening to 0.6 s, filtered 4 phases to 4.5 s, then 2 phases; `final_weak` is the old one).
The snapshot was refreshed (`fsnap/modem.py`; `stream.py` and `turbo.py` are unchanged) and `iterate.path:best` now sits on the new `final`; its verdict cells are running.
The extra cells begun for the old one (quiet, white -15 / -9 / -3) and the known-runs-every-60 trial were stopped unfinished to make room.

## 02:10  referee  no leak from sender to receiver
`limit/referee/leak.py` (write / read / bench), `since.py`, `repeat.py`; pinned copy of the claimed stream (`final_weak`). By reading: `receive` uses the samples, the plan, the message size and the 40 s the sender may last,
nothing of the message, seed, channel or strength; `send` changes no attribute of the modem or its code (compared before and after). By experiment: 40 signals (white and disturbed, -12 and 0 dB, seeds 9100-9109) made in one process,
samples alone saved, read in a fresh process starting from 0 s instead of the bench's Shannon airtime: 40/40 right bodies; airtimes equal the bench's on 39/40 at the first run, 40/40 at the second; `8hs2-patient` 40/40.
The odd one (disturbed 0 dB, seed 9108: 3.19 s against 3.04) is rounding, not a leak: numba's code as just compiled and as loaded from its cache differ in the last digits (fastmath), and that try succeeds on pass 16 of 16. An empty cache
reproduces 3.19, a filled one 3.04, every time. So a marginal trial may move by one try between machines or first and later runs; a shared bench's trials are not exactly repeatable. Verdict: holds.

## 02:12  splice  known symbols part by part, before the 2 phases (tuning seeds 1000-1015, 16 trials a cell, paired)
`limit/splice/pilots.py` on a frozen copy of the integrator's three-part `final` (01:52: 8 filtered phases to 0.6 s, 4 filtered to 4.5 s, 2 phases); `pilot_tune.sh`, `out/pilot_tune.jsonl`. Names: bGrR = in the
parts before 4.5 s a run of R every G symbols; w = the same for the 2 phases; o = opening. Parts end where they do today; tries fall at the same number of coded bits as today's. Tries start at 0.7 of today's airtime.
Change in rate against today's layout (b40r5_w40r5_o20), standard error 0.5-2 in white noise, 1-8 on disturbed:
| layout | white -6 / 0 / +6 dB | disturbed -6 / 0 / +6 dB |
| b60r5 | +0.9 / +3.5 / +4.6 | +0.1 / +1.5 / -1.4 |
| b80r5 | +6.5 / +5.9 / +9.4 | -1.8 / -0.9 / -1.2 |
| b120r5 | +7.5 / +9.8 / +9.3 | -7.9 / -12.3 / -8.4 |
| b40r3 | +4.3 / +3.3 / +5.5 | -2.8 / -5.4 / -7.5 |
| b60r3 | +2.4 / +4.5 / +3.3 | -8.1 / -19.1 / -20.6 |
| opening 10 | +3.0 / +2.5 / +2.4 | +0.5 / +1.5 / +1.4 |
| opening 40 | -0.1 / -1.2 / -3.5 | -2.4 / -2.4 / -2.4 |
Verdict: runs of 3 lose to runs of 5 with the same number of known symbols; every 60-80 and an opening of 10 look like wins, every 120 breaks on disturbed. -12 dB and the 2-phase part running.

## 02:25  nonbin  round 2: a coarser first graph for the strong end (checks on 37 symbols), model and receiver
`nb.Code(1048, 6, base=37)`: first graph 10 checks on 37 symbols each (185 symbols, rate 0.946; two symbols may now share both their checks, which the grower allows only when
nothing else has room), split level by level (10, 20, 40, 80, 160, 30 new symbols) down to checks on 3. 8-phase model, 40 messages, seed 41, bits per data symbol (share of the
whole signal), against the looped turbo code and the base-12 family of the 01:27 entry:
| SNR | turbo | base 12 | base 37 |
| +6 dB | 2.884 (98.4%) | 2.770-2.783 | 2.868 (97.9%) |
| +3 dB | 2.631 | 2.615 | 2.638 (95.9%) |
| 0 dB | 2.253 | 2.279 | 2.262 |
| -3 dB | 1.848 | 1.858 | 1.858 |
| -6 dB | 1.415 | 1.448 | 1.454 |
| -9 dB | 0.959 | 1.039 | 1.045 |
| -12 dB | 0.600 | 0.643 | 0.642 |
| -15 dB | 0.349 | 0.375 | 0.369 |
(checks on 16: 2.772 at +6 dB, no better than 12.) Verdict: win; the +6 dB loss is gone (-0.6%) and nothing is lost below. In the receiver (`nonbin.modem:nb_off`, tuning seeds
1000-1015, 16 trials, white noise): +6 dB 1.63 s against `8hs2-patient` 1.66 s; 0 dB 2.17 s against 2.17 s, and 2.14 s with 30 decoder rounds a pass instead of 8 (kept: 24).
Loss: the weak-signal loop up to 400 bit/s claimed instead of 200: white -6 dB 3.67 s against 3.40 s (16 trials). The bar stays at 200.

## 02:30  nonbin  round 2: the code as a switch in a copy of the combined modem (`limit/nonbin/modem.py`, `code="nb"`), multi-part plans, its own give-up rule and skipping
`limit/nonbin/modem.py` = `limit/final/modem.py` plus the lines marked NONBIN; `limit/nonbin/nb.py` holds the code. With `code="turbo"` (default) it is the integrator's
modem (`nonbin.modem:final_weak40` with 20 passes = `final.modem:final_weak`: same airtimes on the 2 trials checked). A unit (one 6-bit symbol or a multiplied copy) is
2 consecutive data symbols of an 8-phase part, 3 of a 4-phase part, 6 of a 2-phase part; a unit never straddles a join: each part carries whole units and the 0-5 data
symbols left over before a join are sent as known symbols (they lengthen the known run that closes the part). 16 phases (4 bits) are not supported.
Give-up rule and skipping. The trace keeps the integrator's meaning: (information the scaled likelihoods claim, information in the code's beliefs of the message symbols,
scale), the first two in shares of the message. Recorded with the rule off (`NB_TRACE=file`, tuning seeds 1000-1007: white -12 and -6 dB, moderate -12 dB, disturbed
-6 dB, about 19 receptions) and replayed (`limit/nonbin/replay.py`): tries that read had heard at least 0.67 / 0.82 / 0.84 of the message at passes 1 / 3 / 5; hopeless
tries stand still from about pass 5. The turbo bars (.4, .8, .9) would misfire (0.82 and 0.84 heard at passes 3 and 5 on a try that read). Chosen: bars .5 / .65 / .75,
standstill (under .02 gained over 6 passes) in the weak-signal loop ONLY, skipping as built with these bars. Replay: 0 reads cut short, 0 passed over, 30% of the
listening left. Standstill in the plain loop too: 1 read in 8 cut short at white -6 dB (its beliefs sat at 0.8 for six passes, then jumped): loss, dropped.
Settings: 24 passes (40 in the weak-signal loop), 24 decoder rounds a pass, weak-signal loop under 200 bit/s claimed (on the scaled likelihoods), first graph 37.

## 02:39  splice  known symbols: the 2-phase part, and three layouts together (tuning seeds 1000-1015, 16 trials a cell, paired, against today's layout)
Same tools as 02:12. -12 dB, white noise / disturbed (standard error 1.3-2.6):
| 2 phases: every 60 | +2.3 / +5.5 | every 80 | +2.1 / +4.7 | every 25 | -3.7 / -0.7 |
| runs of 10 every 80 | +0.1 / +4.1 | runs of 3 every 24 | +0.5 / +2.4 | |
| before the 2 phases: every 80 | +4.5 / +3.5 | opening 10 | +0.8 / +1.9 | opening 40 | +0.3 / +0.3 |
Together, white / measured / moderate / disturbed:
| layout | +6 dB | 0 dB | -6 dB | -12 dB |
| b80r5_w60r5_o10 | +12.0 / +9.0 / +6.3 / -3.9 | +9.4 / +5.5 / +4.3 / -2.4 | +4.9 / +3.3 / +3.0 / -2.1 | +4.7 / +1.0 / +5.3 / +5.9 |
| b60r5_w60r5_o10 | +7.7 / +5.1 / +6.1 / +4.1 | +6.7 / +3.4 / +5.0 / +3.8 | +5.0 / +5.6 / +4.3 / +2.8 | stopped, to leave time for the verdict |
The third (a40r5_b80r5_w80r5_o10) was not run. Verdict: every 60 throughout with an opening of 10 gains in all 12 cells run; every 80 gains more in white noise but loses on disturbed. Fresh seeds next.
## 02:42  final  the two stream plans on fresh signals: the three-part one breaks the 3% limit there, and loses 5% at -9 dB
`limit/final/GRID.md`, 40 paired trials a cell, percent gain in bit/s over `8hs2-patient`. Seeds 2000-2039, the rule's 16 cells: `final` +4.3 +-0.4 (worst -2.9, moderate -6), `final_weak` +3.8 +-0.3 (worst 0.0).
Fresh seeds 5000-5039, 11 of the 16 cells (no measured paths, no moderate -12): `final` +3.8 +-0.3, worst -3.7 +-1.2 (disturbed -6); `final_weak` +2.3 +-0.2, worst -1.0 +-0.6 (moderate -6).
Outside the rule's cells, seeds 2000-2039, airtime against patient, final / final_weak: white -15 -9.5 / -14.8%; -9 dB +5.5 +-0.9 (6 shorter, 34 longer) / -0.9%; -3 dB -6.3 / -0.7%; quiet -6 dB +2.2 / -2.2%.
Verdict: three parts win the mean, but from -12 to -6 dB they give up 2-10 points against `final_weak`, and the limit holds only on the seeds that chose the plan. Both stay in `modem.py`; which is the default is the orchestrator's call.


## 02:46  iterate  round 3 deliverable `iterate.path:best` on the integrator's `final` of 01:52: no signal later, 0-2.2% sooner
`limit/iterate/path.py:best` = that `final` (filtered 8 phases to 0.6 s, filtered 4 phases to 4.5 s, then 2 phases) + a second try with the three path-fit changes
(`limit/iterate/CHANGES.md`). Snapshot check: `iterate.path:final` reproduces the grid's `final` on moderate 0 dB, 40 signals, none differing (airtime 2.4201 s both).
`limit/iterate/verdict4.sh iterate.path:best "channel snr trials" ...` -> `out/v4.jsonl`, seeds 2000-, paired with `final.modem:final` in `limit/final/out/grid.jsonl` by
`limit/iterate/pair4.py` (ddata environment). White noise 20 signals a cell, fading 40. True symbols: `truesym.py CHANNEL -12 24` -> `out/truesym4.jsonl` (seeds 2000-2023).
| cell | final | best | saved, +- paired s.e. (sooner / later) | true symbols (24) | final behind it | best behind it |
| white -12 | 8.17 s | 7.99 s | 2.2 +-0.6% (9 / 0 of 20) | 7.60 s | 8.7% | 5.1% |
| white -6 | 3.35 | 3.31 | 1.2 +-0.5% (5 / 0) | not run | | |
| white 0 | 1.94 | 1.94 | 0.3 +-0.3% (1 / 0) | not run | | |
| measured -12 | 10.79 | 10.65 | 1.3 +-0.4% (10 / 0 of 40) | running when written | | |
| measured -6 | 4.40 | 4.33 | 1.6 +-0.5% (10 / 0) | not run | | |
| measured 0 | 2.45 | 2.43 | 0.7 +-0.3% (6 / 0) | not run | | |
| moderate -12 | 10.64 | 10.52 | 1.2 +-0.4% (8 / 0) | 9.01 s | 17.9% | 16.9% |
| moderate -6 | 4.59 | 4.58 | 0.2 +-0.1% (2 / 0) | not run | | |
| moderate 0 | 2.42 | 2.42 | 0.1 +-0.1% (1 / 0) | not run | | |
| disturbed -12 | 11.18 | 11.05 | 1.2 +-0.3% (10 / 0) | 8.82 s | 25.4% | 24.2% |
| disturbed -6 | 4.68 | 4.66 | 0.3 +-0.2% (2 / 0) | not run | | |
| disturbed 0 | 2.43 | 2.43 | 0.0% (0 / 0) | not run | | |
(White-noise `final` figures are its means over the same 20 signals; the grid's 40-signal means are 8.32 / 3.40 / 1.97 s.)
Work per signal, best against final: 10 s against about 4 s on white -12 dB, 16 s on disturbed -12 dB; every failed try is made twice.
Verdict: the deliverable holds on both streams: never later, sooner by 1.2-2.2% in every -12 dB cell and by 0-1.6% above. Against the receiver given the true symbols it
closes two fifths of the gap on white noise at -12 dB (8.7% -> 5.1%) and a twentieth on fading (17.9% -> 16.9%, 25.4% -> 24.2%).
What the round found, in order of weight:
1. Getting more out of the unknown symbols before the decoder helps is possible but small. The 2-phase signal times itself does carry the path free of data (mean 0.39-0.61),
   yet at -12 dB one such product is worth 0.03-0.1 of a known sample; as further equations in the fit it lifts the 2-phase part's first soft bits by 4-13%.
2. The first look does not predict the airtime. A 20% better first look (known-symbols fit made three times) moved airtime by under 1%; a first look 7% better through a faster
   fading rate on `disturbed` made airtime 3% WORSE. The loop's later fits decide, and they learn noise level and powers by themselves.
3. Choosing the fading rate from the known runs works as a detector (white noise picks x0.15-0.3 on 8 of 8 signals) and is the larger part of the white-noise gain.
4. The bound (01:33 entry): an unknown path must cost at most 10 / 16% of the rate at -12 dB on moderate / disturbed; the modem pays 23 / 28% (known symbols plus its gap).
   So roughly half of the "gap to the true path" is the price of the path being unknown; what remains is open only to decoding and path-finding done jointly.
Not done: the path's phase as extra states in the search (not built: with a five-copy fading path a common phase is only part of what is unknown, and the squares already
give the low-strength limit of what unknown 2-phase symbols can say); known runs re-thinned on fading (trial stopped unfinished when `final` changed; the bound says
`disturbed` needs more than 12.7%, moderate under 10%, so no single spacing serves both); quiet-path and -15 / -9 / -3 dB cells.

## 02:47  iterate  last cell of the 02:46 table, and a correction to its closing lines
Measured -12 dB, true symbols (24 signals): 8.87 s; on those signals `final` is 16.1% behind it and `best` 14.4%.
Correction: the bound of the 01:33 entry is the MOST an unknown path can cost (10% of the rate on moderate, 16% on disturbed at -12 dB), not the least. So the 02:46 entry's
"`disturbed` needs more than 12.7%" is wrong: what the bound says is that the 23 / 28% the modem pays (known symbols plus its gap to the true path) exceeds what is necessary
by at least 13 / 12 points, and that on moderate even the 12.7% of known symbols alone is more than an ideal receiver would need to spend. It does not say how many known symbols
a practical loop needs; round 2 measured that (every 80 loses up to 23% on disturbed).
No process of this track is left running.

## 02:50  nonbin  round 2: which stream suits the code (tuning seeds 1000-1015, 16 trials, white noise): the filtered openings lose the weak end; 8 phases throughout stays
`limit/bench.py --modem nonbin.modem:NAME --channel awgn --snr=-12,-6,0,6 --trials 16 --seed0 1000`, the new code with its rule and skipping in every one.
| plan | -12 dB | -6 dB | 0 dB | +6 dB |
| `nb_open`: 8 phases filtered to 0.6 s, 4 filtered to 4.5 s, then 2 phases (the plan of `final`) | 8.88 s | 3.47 s | 2.01 s | 1.57 s |
| `nb_four`: 8 filtered to 0.6 s, then 4 filtered for good | 8.68 s | 3.46 s | 2.01 s | 1.58 s |
| 8 phases throughout (rule off, 8 rounds: `nb_off`) | (next entry) | 3.40 s | 2.17 s (2.14 with 30 rounds) | 1.63 s |
| `8hs2-patient` | - | - | 2.17 s | 1.66 s |
The filtered openings keep their 0 and +6 dB gain with the new code (7% and 4%) but at -12 dB they are about 15% slower than 8 phases with it (7.6 s on the verdict
seeds), and no better than `final` with the turbo code (8.32 s there): on 4 filtered phases and on 2 phases the code has little to recover, and the receiver is not
told of the filter. Loss for the weak end. A filtered opening cannot be followed by today's 8 phases at all: the parts of a plan must share the receiver's thinning
(22-sample symbols thin by 11, 30-sample symbols by 10; `stream.Cpm` asserts it), so "filtered opening, then today's 8" and "4 filtered, then today's 8" were NOT run.
Fairness, the turbo code given 40 passes in the weak-signal loop (`nonbin.modem:turbo40`: 8 phases throughout, all receiver switches, rate-1/11 parity), seeds
2000-2023, 24 trials: white -12 dB 8.21 s +-0.09 (6 s work a trial), -15 dB 14.78 s +-0.17 (12 s). With 20 passes (`final.modem:no_splice`, 40 trials): 8.17 s at -12 dB.
More passes give the turbo code nothing; the gain of the new code is the code's.

## 02:52  referee  false reads: none, and the checksum is met at the chance rate; but up to 7 times as many checks per message as `8hs2`
`limit/referee/jobs.py false`, `tally.py`; claimed stream (pinned copy) against `8hs2`, all read from 0 s on. Every comparison of the 24-bit checksum is recorded, so near misses count as evidence.
Noise only: claimed 200 trials (160 of 20 s, 40 of 40 s), `8hs2` 40 of 20 s: no body returned. Signal that stops too early (2.4 s at -6 dB, 5.5 s at -12) and then 10+ s of noise: 24 each, none. A strong 32-byte message read as 128 bytes: 24 each, none.
Different words checked per trial, claimed / `8hs2`: noise 40 / 62, stopped 71 / 62, wrong size 358 / 52. Over the claimed modem's 18304 words the last 8 bits agreed 60 times, the first 8 67 times (chance 71.5 each), the last 12 4 times (chance 4.5): wrong words pass at the chance rate, 2^-24 each.
So false reads (reckoned, not seen): noise 1.1e-7 a try, 2.4e-6 a listening of 20-40 s (`8hs2` 3.7e-6 per 20 s); a strong signal that cannot be read 2.1e-5 (`8hs2` 3.1e-6). Verdict: holds.

## 02:55  referee  other message sizes: a fault. On 512 bytes the claimed stream is slower than today's, because the turn to 2 phases is fixed at 4.5 s
`limit/referee/jobs.py size,scaled`; white noise, seeds 9000-9007, 8 pairs a cell; airtime against `8hs2-patient`. Everything read, nothing wrong.
| message, SNR | patient | claimed | change | turn scaled with message length | change |
| 32 bytes, -12 dB | 2.37 s | 2.27 s | -4.2% +-2.4 (5 shorter / 2 longer) | 2.12 s | -10.3% +-2.7 (7/1) |
| 32 bytes, -6 dB | 0.98 s | 0.97 s | -0.7% +-0.7 (1/0) | 0.97 s | -0.7% +-0.7 (1/0) |
| 512 bytes, -6 dB | 12.94 s | 13.76 s | +6.3% +-1.3 (0/7) | 12.87 s | -0.6% +-0.6 (1/0) |
| 512 bytes, 0 dB | 8.20 s | 9.90 s | +20.8% +-1.8 (0/8) | 8.15 s | -0.6% +-0.6 (1/0) |
Cause: `final/modem.py:SWITCHES["splice"]`, plan (("8hs2", 4.5), ("2rc3", None)): seconds, whatever the size. Mend: turn at 4.5 x (8 size + 24) / 1048 s (`limit/referee/mods.py:scaled`), which leaves 128 bytes as it is.
The `opening` plan (.6 and 4.5 s) is fixed in the same way and was not run. Verdict: "nowhere worse" is false beyond 128 bytes until mended.

## 03:05  nonbin  round 2: the turn to 2 phases, late or never: never (-15 dB, tuning seeds, 16 paired trials)
`nonbin.modem:nb_late` (8 phases, then 2 phases at 400 symbols/s from 8 s on; a unit is then six 2-phase symbols) against `nb_const` (8 phases throughout), white noise
-15 dB, seeds 1000-1015: 13.86 s +-0.18 against 13.50 s +-0.25. The late turn is 2.7% slower, as the model said (on 2 phases the 64-valued code is 3% behind the turbo
code, and 8 phases read whole carry as much as 2). Loss. White -12 dB on the same seeds, for the 02:50 table: `nb_const` 7.67 s +-0.10 against `nb_open` 8.88 s and
`nb_four` 8.68 s. Verdict on the stream: 8 phases throughout, constant power; `nb` = `nb_const`.
## 03:06  final  turn times now go with the message's length (fault found by the referee track; mended in both stream plans)
`Modem.__init__` scales every turn time by (8 * size + 24) / 1048, the .6 s opening included. 128 bytes: same parts as before (225 / 1405 symbols; 1179), so the grid stands.
White noise, 12 paired trials a cell, fresh seeds 6000-6011 (`limit/final/out/size.jsonl`), all read. Airtime, final / final_weak / 8hs2-patient:
512 bytes: 0 dB 7.51 / 8.09 / 8.13 s; -6 dB 13.06 / 13.03 / 13.24. 32 bytes: 0 dB 0.61 / 0.64 / 0.64; -6 dB 0.99 / 1.01 / 1.01; -12 dB 2.33 / 2.21 / 2.38.
Neither plan is behind patient in these cells. Not run: fading, 512 bytes at -12 dB (the 40 s sending limit is near), `opening` with the fixed times.


## 03:10  nonbin  round 2 verdict: the 64-valued code on 8 phases throughout (`nonbin.modem:nb` = `nb_const`), the rule's 16 cells, seeds 2000-2039, 40 trials a cell
`limit/bench.py --modem nonbin.modem:nb_const --channel C --snr=S --trials 40 --seed0 2000 --out limit/nonbin/out/grid.jsonl` (the -12 dB cells in two runs, seeds
2000-2023 and 2024-2039, joined by `limit/nonbin/table.py`); table and every cell's airtime, read count and work in `limit/nonbin/GRID.md`. Constant power, today's
known symbols, a try every 5%, its own give-up rule and skipping. Percent gain in bit/s over `8hs2-patient`, paired (± standard error):
| | white | measured | moderate | disturbed |
| -12 dB | +13.2 ±1.5 | +18.7 ±2.8 | +15.8 ±1.9 | +19.1 ±1.8 |
| -6 dB | +1.0 ±0.9 | +2.6 ±1.4 | +4.7 ±2.0 | +6.5 ±1.7 |
| 0 dB | -1.1 ±0.7 | +0.7 ±1.2 | -0.1 ±1.0 | -0.9 ±0.7 |
| +6 dB | -0.1 ±0.6 | +1.0 ±0.9 | -1.7 ±0.5 | +1.1 ±0.8 |
Mean +5.0 ±0.4, worst cell -1.7. On the same seeds: `final` +4.3 (worst -2.9; -12 dB cells +3.6 / +10.4 / +4.5 / +8.2), `final_weak` +3.8 (worst 0.0; -12 dB cells
+12.4 / +16.9 / +10.5 / +13.2). All 640 trials read, none wrong.
White noise outside the rule: -15 dB 13.47 s +-0.20 (24 trials; `final_weak` 13.53 s, `final` 14.38 s, `8hs2-patient` 15.89 s, all 40 trials); -9 dB 4.82 s +-0.03
(`final_weak` 5.06 s, `final` 5.39 s, `8hs2-patient` 5.11 s); -12 dB 7.62 s +-0.06 (`final_weak` 7.67 s, `final` 8.32 s).
Fairness: `turbo40` on seeds 2000-2023: -12 dB 8.21 s, -15 dB 14.78 s; the new code on the same 24 seeds 7.62 s and 13.47 s: -7% and -9% airtime at equal passes allowed.
Compute (processor seconds a trial, shared machine, rough): -12 dB white 8.1 s (`final_weak` 3.3, `turbo40` 6.4, `8hs2-patient` 4.5); -6 dB 8.6 s; 0 dB 5.9 s;
+6 dB 0.5 s; -15 dB 13.8 s (`turbo40` 11.9). About 2 to 3 times the combined modem's.
Verdict: win by the rule (+5.0 against +4.3 and +3.8, no cell under -3%), with constant power and no splice: it matches `final_weak` at -12 and -15 dB in white noise,
beats it on every fading -12 dB cell (+2 to +6 points) and at -9 and -6 dB, and gives back 1% at 0 dB. It does not have the filtered opening's 4-8% at 0 and +6 dB.

## 03:07  iterate  round 4, idea A: are the soft bits equally honest in weak and strong stretches? No at the first decode; mostly yes one pass later
Base `final_weak` (snapshot `limit/iterate/fsnap`, unchanged since 01:52 except one line that keeps the fitted path for inspection). Tuning seeds 1000-.
`limit/iterate/stretch.py CHANNEL SNR AIRTIME 8 1000`: sent bits in fifths by the fitted path strength at their symbol; per fifth what the soft bits claim (after `honest`),
what they hold, and the scaling that would serve the fifth best. At the first decode, weakest fifth / strongest fifth, and what the best scaling per fifth would add to the
information over the best single scaling (an upper bound for any stretch-by-stretch fix):
| cell | weakest fifth: claims, holds, best scaling | strongest fifth | gain open |
| moderate -12 | 0.159, 0.038, x0.5 | 0.155, 0.220, x1.5 | +6.2% |
| measured -12 | 0.248, 0.109, x0.6 | 0.130, 0.184, x1.25 | +4.7% |
| disturbed -12 | 0.182, 0.110, x0.7 | 0.140, 0.141, x1 | +0.7% |
| white -12 | (fifths there separate the two alphabets, not fades) | | +1.1% |
| moderate / measured / disturbed -6 | x0.7 / x0.7 / x0.85 | x1.25 / x1 / x1 | +1.9 / +0.7 / +0.6% |
| moderate / measured 0 | x0.85 | x1.25 / x1 | +0.3 / +0.2% |
So the lead's premise holds at the first decode on slow fading: beliefs from fades claim two to four times what they hold, beliefs from peaks under-claim.
Cause: the fit shrinks the path by one average factor; in a fade the fitted path is mostly error, at a peak it is shrunk too far.
Fix tried (`path.py Path.listen`, switch `sure=k`, optional `surew` seconds of smoothing): with g the fitted strength at a sample, V the receiver's own `doubt` there and
W = mean g / (mean g + mean V), the search is given the path times max(0, 1 - k W V / g) / W and the doubt times the same. Information at the first decode (best single scaling),
k = 0 / 1 / 1.5 / 2 / 2.5: moderate -12: .1362 .1394 .1440 .1431 .1369; measured -12: .1745 .1770 .1801 .1808 .1760; disturbed -12: .1383 .1379 .1366 .1287 .1223;
white -12: .2150 .2149 .2162 .2115 .1966; moderate -6: .3227 .3258 .3273 .3272 .3228; disturbed -6: .2927 .2950 .2998 .2996 .2942; moderate 0: .6489 .6522 .6515 .6515 .6516.
With strength smoothed over +-0.5 s and k = 2: moderate -12 .1448, measured -12 .1856 (+6%), disturbed -12 .1350 (-2%), white -12 .2188 (+2%). k = 3 or more destroys everything.
Inside the weak-signal loop (`stretch2.py moderate -12 9.5 8 1000 N variant`), information at pass 0 / 1 / 3: final_weak .1356 / .1635 / .1571 (gain still open to per-fifth scaling
+8.5 / +3.2 / +3.1%); k = 2: .1442 / .1653 / .1559; k = 2 smoothed: .1448 / .1677 / .1595. The loop's own refit (from the decoder's word only) removes most of the
stretch-by-stretch dishonesty by pass 1; the fix then adds 1-3%, not 6%.
Airtime, `tune4.sh 20 "moderate -12 5.0" final_weak k20 k15 k20w5`, 20 signals, paired (`pairt.py`): k = 1.5: -0.3 +-0.5% (1 sooner, 2 later); k = 2: -0.6 +-0.6% (2 / 4);
k = 2 smoothed: +0.4 +-0.6% (2 / 1); final_weak 10.47 s.
Verdict on A so far: no-go. The effect is real at the first decode and is already undone by the weak-signal loop one pass later; airtime does not move by one standard error on
the cell where the first decode gained most. Measured -12 and disturbed -6 airtimes still running.

## 03:10  splice  known symbols: every 60 with an opening of 10 wins on fresh seeds, +4.3% over the 16 cells
`limit/splice/pilot_final.sh` -> `out/pilot_final.jsonl`, `.log`. Seeds 2000-2039, bench rules, paired with the integrator's own 40 trials of `final.modem:final` (three-part stream, as of 01:52). Gain in bit/s, percent (standard error), white / measured / moderate / disturbed:
| layout | +6 dB | 0 dB | -6 dB | -12 dB | mean of 16 | worst |
| `splice.pilots:best` = b60r5_w60r5_o10, 40 trials | +8.4 (.8) / +5.6 (.9) / +7.7 (.8) / +3.9 (.9) | +6.9 (.8) / +5.4 (1.1) / +5.7 (1.4) / +3.3 (1.2) | +4.0 (1.0) / +2.9 (1.3) / +4.1 (1.8) / +0.6 (1.7) | +5.0 (1.0) / +2.4 (1.9) / +3.2 (1.4) / 0.0 (1.2) | +4.3 (0.3) | 0.0 |
| b80r5_w60r5_o10, 24 trials | +11.3 / +7.5 / +10.8 / -20.2 (8.6) | +8.0 / +7.7 / +7.1 / -11.9 (5.9) | +6.4 / +5.3 / +4.3 / -5.4 (2.3) | +5.3 / +3.1 / +1.9 / -3.8 (2.5) | +2.3 (0.8) | -20.2 |
| `splice.pilots:native` (best's layout by `every=(60,), opening=10` alone), 24 trials, white / disturbed only | +4.9 / +1.8 | +4.2 / +2.3 | +4.3 / +1.9 | not run / -0.3 | 7 cells: +2.7 (0.6) | -0.3 |
All read, none wrong, no false claims. Had every message been read after the same number of coded bits, the thinner layout would have given +7.2%; the path fit gives back about 3 points, all of the gain on disturbed at -12 dB.
Verdict: WIN, `best`. Every 80 breaks the 3% rule on disturbed. Not run: thinning only the first 0.6 s or only the 4 phases on all cells, every 70, blind finding with the thinner runs (`explore/find.py`), other message sizes.
Next: again after `iterate.path` is merged, since a better path fit may bear fewer known symbols.

## 03:12  iterate  round 4, idea B: what limits the weak-signal loop late on (the path, not the feedback; and the feedback's faults cannot be seen from inside)
`limit/iterate/endloop.py CHANNEL SNR AIRTIME TRIALS 1000 N`: `final_weak`'s weak-signal loop is run to pass N; for the signals not yet read, the search is run again from that
state five ways (same noise weights, no allowance for path error; information per sent bit at the best single scaling of the result).
| cell, airtime, pass (signals unread) | as it is | path fitted from the true symbols | no feedback | true-symbols path, no feedback | feedback at its most truthful scaling | feedback claims / holds |
| moderate -12, 9.5 s, pass 1 (8 of 8) | 0.1674 | 0.2152 | 0.1613 | 0.2085 | 0.1675 (x1.08) | 0.090 / 0.080 |
| moderate -12, 9.5 s, pass 6 (6 of 8) | 0.1439 | 0.1754 | 0.1448 | 0.1773 | 0.1457 (x0.57) | 0.098 / -0.012 |
| moderate -12, 10.5 s, pass 3 (9 of 12) | 0.1889 | 0.2171 | 0.1810 | 0.2089 | 0.1890 (x1.09) | 0.159 / 0.130 |
| disturbed -12, 10.5 s, pass 3 (11 of 12) | 0.2024 | 0.2407 | 0.1911 | 0.2285 | 0.2028 (x0.92) | 0.215 / 0.188 |
| moderate -6, 4.2 s, pass 3 (7 of 12) | 0.2596 | 0.2892 | 0.2560 | 0.2851 | 0.2610 (x2.64) | 0.007 / 0.026 |
(The code needs about 0.218 per sent bit at 9.5 s and 0.201 at 10.5 s on these -12 dB streams. The true-symbols fit is a kind ceiling: it leans toward the truth.)
Findings:
1. Scaling the decoder's feedback perfectly, with the true bits in hand, changes what the search returns by under 0.5% in every row. Calibrating the feedback is not a lever.
2. The feedback as a whole is worth 2-6% to the search while the try is alive, and nothing or less once it is lost (pass 6 at 9.5 s: it claims 0.098 a bit and holds -0.012;
   the search does as well without it). A try that fails was short from pass 1 (0.167 against 0.218 needed); nothing done later in the loop can read it.
3. The receiver cannot see the bad feedback from inside: the factor that makes feedback and soft bits agree as honest, independent evidence would (the same test `honest` uses
   between the code's halves) comes out x1.0-1.2 on the six lost signals where the truth wants x0.2-0.7. The soft bits were made with that feedback and share its errors.
4. The one large term in every row is the path: +15-29% with the true symbols' fit, at pass 1, 3 or 6 alike. That is the term rounds 2 and 3 could not reach before the decoder
   has converged, and a refit that weighs the decoder's beliefs by their uncertainty is what the weak-signal loop already does (and budget's stricter form of it gained nothing).
Airtime of the cheap variants, `tune4.sh 20 "CELL" ...`, 20 tuning signals, paired with `final_weak` (`pairt.py`), saved +- s.e. (sooner / later):
| | k = 1.5 | k = 2 | k = 2, smoothed 0.5 s | feedback x 0.6 instead of x 0.8 | both |
| moderate -12 (final_weak 10.47 s) | -0.3 +-0.5% (1 / 2) | -0.6 +-0.6% (2 / 4) | +0.4 +-0.6% (2 / 1) | -0.5 +-0.4% (1 / 3) | 10.52 s, about -0.5% |
| measured -12 (final_weak 10.01 s) | running | | -0.7 +-1.4% (5 / 4) | | |
Verdict on B: no-go. Nothing here moves airtime by one standard error; no verdict trials spent. `iterate.sure:best` is therefore `final_weak` itself.

## 03:12  referee  fresh seeds: the weak-signal gains hold; at -6 dB on fading the claimed stream is level, not proven "nowhere worse"
`limit/referee/jobs.py fresh|late`, `tally.py` -> `out/tally.txt`. Claimed stream (pinned copy, `final_weak`), seeds 9000-9030 (31 of the 40 planned; disturbed 0 dB 30), 128 bytes. All 929 readings right. The bench's second decoding of the claimed airtime was left out here to save time.
Change in airtime against `8hs2` / against `8hs2-patient` (pairs shorter/longer than patient):
white -15 -20.1% +-2.0 / -14.8% +-0.8 (31/0), 75 bit/s; -12 -11.8% +-1.0 / -10.1% +-1.0 (29/0), 132 bit/s; -6 -1.7% / -0.8% +-0.3 (5/0); 0 dB -0.3% / -0.3% +-0.2 (2/0).
measured -12 -14.3% +-1.8 / -10.3% +-1.3 (28/1); -6 -0.9% / -0.7% +-1.1 (8/8); 0 dB -0.4% / -0.2% +-0.4 (3/1).
disturbed -12 -19.6% +-3.2 / -11.7% +-1.0 (29/2); -6 +0.6% / +1.2% +-0.8 (6/14); 0 dB -1.4% / -0.9% +-0.4 (5/0).

## 03:12  referee  mistuned, mistimed and drifting signals: the claimed stream suffers no more than today's
`limit/referee/jobs.py off`; shifts applied to the received samples, direction by seed; seeds 9000-9007, 8 pairs a cell (24 were asked for; time ran out), white and disturbed at -12 and -6 dB. Not run: 5 Hz and 5 ms apart from each other.
Change of airtime against the same modem on centre, claimed / `8hs2-patient`, range over the four cells: 5 Hz with 5 ms -0.3 to +1.2% / 0 to +2.4%; 2 Hz with 1 ms 0 to +1.0% / 0 to +1.9%; drift of 0.1 Hz/s -1.2 to +3.5% / +1.6 to +5.4%.
At -12 dB the gain over patient stays 8.8-10.3% off centre (8.6-8.8% on centre, same signals). Nothing unread, nothing wrong in 192 readings. Verdict: holds.

## 03:14  nonbin  round 2: what the give-up rule costs the new code on the verdict seeds (nothing measurable), and a safer pair of bars
`nonbin.modem:nb_off` (the same modem, rule and skipping off), seeds 2000-2039, 40 trials, against `nb_const`: white 0 dB 2.15 s against 2.15 s; disturbed 0 dB 2.54
against 2.54; white +6 dB 1.64 against 1.64; moderate +6 dB 1.87 against 1.87. So the 1-2% the new code gives back at 0 and +6 dB is the code's high-rate end, not the
rule. Replay of the recorded tries (`limit/nonbin/replay.py`, all traces: tuning seeds at -12 and -6 dB, verdict seeds at 0 and +6 dB, about 180 receptions): bars
.5 / .65 / .75 (as run) cut 1 read short (disturbed 0 dB, 0.73 heard at pass 5; it reads one try later), bars .5 / .6 / .7 cut none, for 3% more listening.
Recommended to the integrator: .5 / .6 / .7. The factories keep the bars the verdict was run with. Rule off costs about twice the listening overall (3 times at -12 dB).
Not run in round 2: the 512-valued code for a 2-phase part (no 2-phase part is left in the chosen stream); a filtered opening in front of 8 phases at a matching
symbol rate (it needs an 8-phase part with 22- or 33-sample symbols; untested); tries every 2.5%; fading channels at -15 and -9 dB; the Rust receiver.

## 03:12  referee  correction to the fresh-seeds entry above: 927 different readings, not 929
127 of them ran twice (two queues met) and came out the same each time. Seeds are 9000-9030 (disturbed 0 dB 9000-9029). The numbers are unaffected.

## 03:15  iterate  round 4 closed: the last tuning airtimes, and what `iterate.sure:best` is
The cells still running at 03:07 / 03:12 (20 tuning signals, paired with `final_weak`, saved +- s.e., sooner / later):
measured -12: k = 1.5: -0.7 +-0.9% (3 / 5); k = 2 smoothed: -0.7 +-1.4% (5 / 4). disturbed -6 (final_weak 4.54 s): k = 1.5: +0.6 +-0.9% (5 / 3); k = 2 smoothed: -0.5 +-1.1% (3 / 4).
moderate -12, k = 2 smoothed with feedback x 0.6: -0.4 +-0.8% (2 / 3).
Nine variant-cells in all, none beyond one standard error, six of them on the wrong side of zero. Both ideas: no-go. No verdict trials were spent, as instructed.
`iterate.sure:best` is `final_weak` with every switch off; on the grid's moderate 0 dB cell (seeds 2000-2039) it gives the grid's airtimes signal for signal (40 of 40).
`limit/iterate/CHANGES.md` opens with a round-4 section saying there is nothing to merge and what the unused switches are.
Why nothing was there to win, in one line each:
- The stretch-by-stretch dishonesty of the first decode is real on slow fading (fades claim 2-4 times what they hold) but the weak-signal loop's first refit already removes most of it.
- Late in the loop the only large term is the path itself; the feedback's scaling is worth under 0.5% even with the true bits in hand, and its faults cannot be seen from inside.
- A try that fails is short of information from its first pass, so the end of the loop is the wrong place to look for airtime.
No process of this track is left running.

## 03:15  referee  the turn-time mend works in `final_weak`; `final` gains at 512 bytes, 0 dB and is slightly behind in two cells
`limit/referee/mended.py`, live `limit/final/modem.py` (sha1 62cf5b8a), white noise, seeds 9000-9007, 8 pairs a cell, airtime against `8hs2-patient`; all read, none wrong, no false airtime claims.
`final_weak`: same airtime as the referee's scaled version on 32/32 trials, so the fault at 512 bytes is gone (512 bytes -0.6% at 0 and -6 dB; 32 bytes -10.3% at -12, -0.7% at -6 dB).
`final`: 512 bytes -8.1% at 0 dB (8 shorter / 0 longer), +2.6% at -6 dB (2/6); 32 bytes +2.0% at -12 dB (3/5), -2.9% at -6 dB (5/3).

## 03:19  nonbin  round 2: white noise -15 dB brought to 40 trials
Seeds 2024-2039 added (`--seed0 2024` and `2032`, 8 trials each: 13.42 s and 13.64 s). `nb_const`, 40 trials, seeds 2000-2039: see `limit/nonbin/GRID.md`
(`final_weak` 13.53 s, `final` 14.38 s, `8hs2-patient` 15.89 s on the same seeds).

## 03:22  splice  blind finding with thinner known symbols: runs every 60 break it at -12 dB and below; an opening of 10 does not
`limit/splice/blind.py` (`out/blind.jsonl`, `blind.log`, `blind2.log`). `explore/find.py:find` untouched, given the leading 8-phase part of the stream only (its patterns are for one alphabet and symbol rate, so on `final_weak`
it has 4.5 s to look at and on 8 phases throughout its full 8 s). Signal at a random place in 16 s of white noise, start 1-3 s, +-3 kHz. Seeds 3000-3039, 40 signals a cell, the same for every layout.
Found, of 40 (layout = opening-spacing):
| stream, channel, dB | 20-40 (today) | 10-40 | 20-60 | 10-60 | 20-50 | 10-50 |
| 8 phases, white -12 | 40 | 40 | 40 | 39 | 40 | 40 |
| 8 phases, white -15 | 23 | 31 | 1 | 2 | 7 | 9 |
| 8 phases, disturbed -12 | 27 | 29 | 8 | 10 | 22 | 22 |
| 8 phases, disturbed -15 | 5 | 2 | 0 | 0 | 1 | 1 |
| 8 then 2, white -12 | 39 | 35 | 21 | 8 | | |
| 8 then 2, white -15 | 1 | 4 | 0 | 0 | | |
| 8 then 2, disturbed -12 | 11 | 10 | 1 | 0 | | |
| 8 then 2, disturbed -15 | 1 | 0 | 0 | 0 | | |
| both streams, -6, white and disturbed | 40 | 40 | 40 | 40 | | |
Error of what is found is the same for all layouts: start 0.3 ms rms in white noise (0.4-0.6 on disturbed, about +1 ms, the middle of its two paths), frequency 0.3 Hz rms. No false finds. At -12 dB in white noise a
signal is noticed after 2.8 s with today's layout, 4.8-5.0 s with every 60.
Letting the finder listen for 16 s (`find.WINDOWS` with 16 added; 26 s of audio; `out/blind_long.jsonl`), 8 phases throughout: | 20-40 | 10-40 | 20-60 | 10-60 |
| white -12 | 40 | 40 | 40 | 40 | white -15 | 40 | 40 | 23 | 25 | disturbed -12 | 40 | 39 | 37 | 35 | disturbed -15 | 23 | 21 | 1 | 4 | (one false find, 10-40).
Verdict: every 60 is a LOSS for finding; opening 10 with every 40 is as good as today's on 8 phases throughout. The turn to 2 phases itself costs finding (27 -> 11 on disturbed -12) until the finder also knows the 2-phase runs.

## 03:23  iterate  round 5: residual path error as a search state: no-go (it recovers 0-2% of the gap; a perfect one would recover 34-81%)
Built: `limit/iterate/resid.py:search_r` = the search with an extra state for one common complex factor on the whole fitted path (levels of phase x size, stationary weights centred
on 1, slow moves between neighbouring levels each symbol), summed over forwards and backwards; `grid()` makes the levels. With a single level it returns the ordinary search's
result exactly (checked). Cost: 0.06-0.3 s a search with 9-36 levels against 0.01 s.
Test, no airtime runs: `limit/iterate/residtest.py CHANNEL SNR AIRTIME 10 1000 N settings...`. `final_weak`'s weak-signal loop is run to pass N on 10 tuning signals (seeds 1000-1009); for
those not yet read the search is repeated from that state, same priors and noise weights: (i) fitted path as today, (ii) path fitted from the true symbols, (iii) fitted path with the
residual state, (iv) fitted path times the best common factor there could be (the true-symbols fit projected on the fitted path, moment by moment). Information per sent bit.
| cell, airtime, pass | (i) fitted | (ii) true symbols | (iii) residual state, best setting | share of the gap | (iv) perfect common factor | share of the gap |
| moderate -12, 9.5 s, pass 1 | 0.1868 | 0.2304 | 0.1876 | +2% | 0.2015 | +34% |
| moderate -12, 9.5 s, pass 3 | 0.1831 | 0.2111 | 0.1834 | +1% | 0.2016 | +66% |
| measured -12, 9.0 s, pass 1 | 0.2063 | 0.2459 | 0.2067 | +1% | 0.2270 | +52% |
| measured -12, 9.0 s, pass 3 | 0.2235 | 0.2473 | 0.2239 | +2% | 0.2428 | +81% |
| white -12, 7.4 s, pass 1 (control) | 0.2462 | 0.2658 | 0.2471 | +5% | 0.2593 | +67% |
| disturbed -12, 9.5 s, pass 1 | 0.1751 | 0.2307 | 0.1763 | +2% | 0.1849 | +18% |
| moderate -6, 4.2 s, pass 1 | 0.3747 | 0.3991 | 0.3754 | +3% | 0.3843 | +39% |
| disturbed -6, 4.4 s, pass 1 | 0.3491 | 0.3836 | 0.3498 | +2% | 0.3537 | +13% |
| measured 0, 2.4 s, pass 1 | 0.4685 | 0.4955 | 0.4703 | +7% | 0.4708 | +8% |
Settings tried (phases, sizes, mean-square spread about 1, moves a second): 12 or 16 phases round the circle with spread 0.2-1 and 1-10 moves; 9 or 13 phases 8-10 degrees apart about 0
with spread 0.12-0.25 and 0.3-3 moves (matched to the perfect factor, which departs from 1 by 0.12 in mean square and is still 0.59 alike after 0.4 s); with one size or three.
All fall between -14% and +7% of the gap; three sizes or a wide spread lose.
Reading: the model is not the fault on slow fading: one common factor can express 60-90% of the fit's error there and would recover a third to four fifths of the gap if it were
known (on `disturbed`, two paths fading apart, only half and 13-18%). The search cannot find it. Known symbols are already spent in the fit; 8-phase data at this strength do not
pin a phase to 15 degrees between known runs; and the decoder's priors at these passes hold 0.08-0.13 bit a bit. Summing over a factor that the data cannot place only spreads the
beliefs. This is the same wall as rounds 2-4 from the other side: the path knowledge that is missing is not in the signal before the decoder has converged.
Verdict: no-go (the bar was a third of the gap on fading). No airtime runs, no verdict trials, no factory `iterate.resid:best`. No process of this track is left running.
## 03:22  final  the 64-valued code is now `final`; names fixed
`final.modem:final` = 64-valued code, 8 phases throughout, bars .5 / .6 / .7. `final_turbo` (alias `final_weak`) = turbo code, 8 then 2 phases. `final_open` = the three-part stream that was called `final` from 01:57 until now.
`same.py 4`: against `nonbin.modem:nb_const`, 4 signals each at white -12, moderate -6, disturbed 0, white +6 dB: airtimes identical in all 16 (three cells with nonbin's own bars, disturbed 0 with the new ones).
Known runs every 60 (`final60`) now being measured on the 16 cells.


## 03:30  iterate  round 6: are the 64-valued code's beliefs honest? Into the code: yes at first, 25-33% too much late in failing tries. Back to the search: off both ways by pass
Snapshot of `limit/nonbin/{modem,nb}.py` (02:48) in `limit/iterate/nsnap/`; `limit/iterate/nbh.py:Nbh` is its `loop_nb` line for line plus a probe and the two scalings as settings.
`limit/iterate/nbtable.py CHANNEL SNR AIRTIMES TRIALS 1000`: each tuning signal is tried at two airtimes about where `nb` reads; per pass, per sent unit (6 bits), in bit per bit:
what the likelihoods going INTO the code claim and hold after the scaling (the power 0.3-1.0 that makes the checks most likely), and the power that would have held most; the same for
the unit priors coming BACK (the code's word less the unit's own evidence, to the power 0.8 in the weak-signal loop, 1.0 in the plain loop).
White -12 dB (6 signals x 7.3, 7.8 s; 7 tries read, 5 not), tries that do not read / tries that read:
| pass | scale chosen | INTO: claims, holds (best power) | BACK: claims, holds (best power; used 0.8) |
| 1 | 0.50 / 0.54 | 0.177, 0.180 (0.50) / 0.192, 0.183 (0.50) | 0.221, 0.267 (1.05) / 0.274, 0.307 (0.92) |
| 2 | 0.98 / 0.99 | 0.193, 0.190 (0.98) / 0.200, 0.203 (0.99) | 0.293, 0.329 (0.86) / 0.387, 0.435 (0.91) |
| 3-4 | 0.98 / 0.95 | 0.204-0.209, 0.197-0.199 (0.95) / 0.220-0.250, 0.221-0.238 | 0.340-0.365, 0.356-0.368 (0.83) / 0.585-0.701, 0.590-0.683 (0.83-1.0) |
| 6-8 | 0.95 / 0.80 | 0.216, 0.201 (0.90) / 0.244, 0.230 (0.75) | 0.416-0.458, 0.366-0.357 (0.76-0.68) / (3 slow tries) 0.77-0.79, 0.43-0.48 (0.55) |
| 12-16 | 0.90 | 0.255, 0.229 (0.80) | 0.67, 0.47 (0.50) |
Moderate -12 dB (8 signals x 9.0, 9.8 s; 4 read, 12 not), tries that do not read:
| 1 | 0.34 | 0.084, 0.091 (0.37) | 0.087, 0.128 (1.13) |
| 2-3 | 0.82-0.88 | 0.122-0.132, 0.110-0.119 (0.74-0.84) | 0.181-0.236, 0.190-0.232 (0.87) |
| 4-12 | 0.93-0.98 | 0.160-0.175, 0.128-0.131 (0.70-0.82) | 0.335-0.450, 0.269-0.228 (0.67-0.53) |
White -6 dB, plain loop, back power 1.0 (8 signals x 3.05, 3.3 s; 3 read, 13 not), tries that do not read:
| 1 | 0.63 | 0.373, 0.417 (0.76: holds 0.439) | 0.079, 0.067 |
| 2-3 | 0.56-0.59 | 0.424-0.431, 0.435-0.439 (0.58-0.63) | 0.135-0.178, 0.090-0.099 |
| 4-24 | 0.63-0.69 | 0.478-0.511, 0.452-0.463 (0.56-0.58) | 0.255-0.390, 0.110-0.159 (0.87 falling to 0.64) |
(tries that read at -6 dB: into the code honest to 2%; back 0.213, 0.193 and 0.482, 0.425 at passes 1-2.)
Reading:
- INTO the code, the scale judge is right to under 10% for the first three passes at -12 dB (and it finds the big first-pass correction, x0.34-0.55, by itself). In tries that go on
  failing it then settles near 0.95 where 0.75-0.8 is true (claims 25-33% too much on moderate): the judge is fooled once the code's own errors are back in the likelihoods. At -6 dB it
  starts 11% too LOW (0.63 chosen, 0.76 best: its steps of 0.1 are coarse there) and ends 9% too high.
- BACK to the search, weak-signal loop: the fixed power 0.8 is too small at pass 1 (best 0.9-1.1: the priors under-claim by 11-32%), right at passes 2-3 (best 0.83-0.9), and too large
  from pass 4 on in tries that do not read (best 0.67 falling to 0.5; claims up to twice what is held).
- BACK, plain loop (-6 dB), power 1.0: in tries that do not read the priors claim two to three times what they hold from pass 2 on (best power 0.87 falling to 0.64).
- The path refit: the port kept the rule. In the weak-signal loop `P` is the per-symbol marginal of `spread(post, ll, ...)`, the code symbol's posterior less the unit's own
  likelihood, so neither symbol of a pair sees its own evidence (nor its partner's); in the plain loop `P` includes the symbol's own evidence, as designed for strong signal.
Schedules that follow the measured best powers are being tried for airtime (`nbh.py` v1-v4, `tune6.sh`).

## 03:30  nonbin  round 3: other message sizes broke at build (mended); where a pass spends its time
Broke: `nb.Code(.., base=37)` asserted 2K divisible by 35, true only for 128 bytes; 32, 64, 256 and 512 bytes all failed at construction. Mended in `nb.py`: the
first graph has round(2K/35) checks (at least 2), each on 37 symbols or one more or fewer (`peg` takes a degree per check); the 128-byte code is bit for bit as before
(md5 of graph, weights, generator, stream order). Sizes now: 32 bytes K 47 (141 code symbols, 94 checks, first graph 3 checks / 50 symbols), 64: K 90, 256: K 346,
512: K 687 (2061 symbols, 1374 checks, built in 0.8 s). The tries schedule, the bars and the 40 s limit are all in shares of the message or of time and needed no change.
Profile (`limit/nonbin/prof.py -12 6.6`, one 128-byte signal, a failed try of 40 passes): 3.46 s, of which 46 listens 1.44 s (31 ms each) and 51 ms a pass for the rest:
decoder 24 rounds 18-34 ms, the scale judge 5 ms, the remainder the receiver's own notch and bookkeeping. With 8 decoder rounds: 33 ms a pass for the rest (2.84 s).
So the new code's cost over the turbo receiver is (a) 24 decoder rounds a pass and (b) more passes and tries run to the end, not the search.
Replay of recorded tries (`limit/nonbin/replay2.py`, `cost.py`; rule-off traces of round 2, about 180 receptions): at -6 and 0 dB 80-93% of the listening goes to
failed tries that run all 24 passes (the plain loop had no standstill rule); at -12 dB 69% goes to tries the standstill rule stops. Standstill judged by NEW HIGHS (no
new high by .02 in heard or believed within the last L passes, belief under a ceiling): plain loop L 6, ceiling .7 and weak loop L 4: no read cut short, none passed
over, 77% of the round-2 listening (70-75% at -6 and 0 dB, 91% at -12 dB). Passing over the next try after a failure that believed under 0.3: 2 reads passed over. Loss, dropped.

## 03:32  calc  round 5, on paper: constant-power shapes for a receiver that reads the signal as a whole
`cd limit/shape && uv run --with numba --with numpy --with scipy python paper.py` (and `paper2.py`, `paper3.py`) -> `paper.log`,
`paper3.log`, `paper.jsonl`. As a whole, bit/s through the search named, white noise, known channel, 10000-40000 symbols;
percent against today's 8 phases (195 / 426 / 643 / 790 bit/s at -12 / -6 / 0 / +6 dB). A smaller search leaves symbols out
of its table and counts what that misses as noise (round 2's method).
Larger step (round 1's best at the weak end), all 8 phases:
- step 3/16, Gaussian x3, 232/s: 1024 histories +2.1 / +3.9 / -4.4 / -12.8%. step 1/6, 250/s: exact (3072) +4.9 / +6.6 /
  +2.7 / -5.3%, 384 histories +0.4 / +2.0 / -5.0 / -9.5%. step 5/32, 260/s: 2048 histories +2.1 / +3.7 / -0.8 / -4.1%.
  LOSS by the rule set for this round (at or above today's at every strength): they run out of symbols a second above
  0 dB, and a small search takes back most of what they gain below. They are also not a `KINDS` line: the receiver's
  table is built on "a symbol names one of M phases", which holds only for a step of 1/M.
The usual step with a longer pulse (a `KINDS` line), 8 phases:
- Gaussian 0.3 x3 (296/s): exact 4096 histories +1.1 / +2.2 / +3.6 / +9.2%; 512 histories -0.3 / +0.6 / 0.0 / +4.1%.
- raised cosine x3 (307/s): 4096: +1.2 / +2.4 / +3.8 / +11.2%; 512: -0.7 / +0.2 / -1.0 / +2.1%. half sine x3 (333/s): 4096:
  +0.8 / +0.9 / +0.8 / +10.6%. raised cosine x4 (359/s): 4096: +1.7 / +2.7 / +2.3 / +10.8%; 512 in the middle: +0.2 / +0.8 /
  -0.5 / +4.6%.
- **Gaussian 0.25 x4 (326/s): 4096 histories +2.2 / +4.4 / +6.1 / +15.1%; 512 histories on the two symbols in the MIDDLE
  of the pulse +1.5 / +3.4 / +5.2 / +14.3%** (the table misses -27 dB). The best found; BT 0.22-0.3 are within 2 points.
But the code swaps SYMBOLS with the search, so the loop starts from a one-symbol-at-a-time reading. Same 512-history
search, whole samples a symbol, as a whole | one symbol at a time in one pass, against today's (195 / 426 / 643 / 790 |
168 / 386 / 610 / 786):
| Gaussian x4 | as a whole | one symbol at a time |
| BT 0.23, 24 samples (333/s) | +1.2 / +3.1 / +3.8 / +12.8% | -5.4 / -3.2 / -5.0 / +0.9% |
| BT 0.25, 25 samples (320/s) | +1.2 / +2.8 / +3.9 / +12.4% | -4.0 / -2.1 / -2.9 / +5.0% |
| BT 0.28, 26 samples (308/s) | +1.4 / +3.2 / +4.4 / +11.5% | -2.0 / -0.1 / +0.1 / +8.0% |
| BT 0.30, 27 samples (296/s) | +1.1 / +2.3 / +3.4 / +8.8% | -1.3 / +0.1 / +0.4 / +7.0% |
| BT 0.32, 28 samples (286/s) | +0.7 / +1.4 / +2.1 / +5.9% | -0.8 / +0.1 / +0.2 / +5.0% |
| BT 0.35, 29 samples (276/s) | +0.5 / +0.8 / +1.2 / +3.1% | 0.0 / +0.6 / +0.5 / +2.9% |
Verdict: on paper a constant-power shape of today's search size exists that is above today's at every strength as a
whole (+1 to +3% up to -6 dB, +4 to +5% at 0 dB, +9 to +14% at +6 dB); the longer the pulse, the worse the reading the
loop starts from. Next: the receiver.

## 03:33  calc  round 5: the long pulse in the receiver with the 64-valued code, and its width
`limit/shape/kinds.py`: the sent glide of a symbol lasts 4 symbols (Gaussian) while the receiver's table keeps histories of
3 phases (512): the glide starts one symbol early, so the two tones in the table are the two in mid-glide. Three
functions of `limit/final/stream.py` (area, spliced, table) get a second branch at run time for the kinds listed; nothing
is edited. The receiver is a SNAPSHOT of `limit/nonbin/modem.py` and `nb.py` as committed (02596ad) in `limit/shape/nbmodem.py`,
`nbcode.py`, because the track was editing its files (a run of `nonbin.modem:nb` broke mid-way at 03:27 on a typing error).
`shape.kinds:nb` = that snapshot on today's 8 phases = `nb_const` of `limit/nonbin/GRID.md`.
Width (`width5.py`): long random run by density / total power, then 0.62 s pieces of 300 frames by the project's
measure (1024-sample segments) at 0 s, 2 s, 5 s:
| today 8hs2 | 485 / 497 / 497 and 376-382 Hz | 500 / 406, 500 / 391, 500 / 391 |
| `8g24` BT 0.23, 24 samples | 485 / 497 / 497 and 390 Hz | 500 / 406, 500 / 406, 516 / 406: over on one piece |
| `8g27` BT 0.30, 27 samples | 485 / 497 / 499 and 383-390 Hz | 516 / 391, 500 / 391, 500 / 391: over on the opening piece |
| `8g28` BT 0.32, 28 samples | 485 / 493 / 491 and 375-380 Hz | 500 / 391 on all three: inside, as today's |
All constant power. First looks, tuning seeds (seed0 1000), white noise: `g24` 2.18 s at 0 dB and 1.57 s at +6 dB (4
trials; nb 2.13-2.15 and 1.61): -2% and +3%, near the one-symbol-at-a-time figure, not the as-a-whole one. `g27` +6 dB
1.53 s (16 trials). `g28` +6 dB 1.57 s (16 trials). Only `g28` is inside the width rule on short pieces, so it goes to
the 16 cells.
## 03:36  orchestrator  DECISION for the integrator: known symbols in `final`
From splice's blind-finding entry (03:22): runs every 60 are NOT to go into `final`, `final_turbo` or `final_open`, whatever they
gain on the bench, because the project's finder then misses most signals at -15 dB (23 -> 1 of 40 in white noise) and on
`disturbed` at -12 dB (27 -> 8). Keep runs of 5 every 40. An opening of 10 instead of 20 does not hurt finding on 8 phases
throughout: adopt it in `final` if it gains on the 16 cells with no cell worse than -3%, else keep 20. Every 60 may be kept only as
a named variant (`final_thin`) with the finding loss stated beside it. Also for the README: the turn to 2 phases itself costs
finding (27 -> 11 found on `disturbed` at -12 dB) until the finder is taught the 2-phase runs, so that is a cost of `final_turbo`
that `final` does not have.


## 03:45  calc  round 5: the long pulse on the bench with the 64-valued code: no win; today's 8 phases stay
`limit/shape/t5.sh` -> `limit/shape/runs.jsonl`; `grid5.py`. `shape.kinds:g28` = 8 phases, step 1/8, Gaussian glide (BT 0.32)
over 4 symbols, 28 samples a symbol (285.7 symbols/s), constant power, 512 histories, code `nb` with its give-up rule and
skipping; the only long pulse inside the width rule on half-second pieces (03:33 entry). Against the same receiver on
today's 8 phases (`nb_const`, `limit/nonbin/out/grid.jsonl`) on the same trials, seed0 2000, 24 trials a cell, percent
gain in bit/s with paired standard error (airtime s, shape against today's):
| white -12 dB | -0.4% +-1.2 (7.65 / 7.62) |
| white -6 dB | -1.9% +-0.9 (3.43 / 3.36) |
| white 0 dB | -1.5% +-0.8 (2.19 / 2.16) |
| white +6 dB | +3.0% +-0.5 (1.59 / 1.63) |
| measured -6 dB | -1.5% +-1.4 (4.36 / 4.30) |
| measured +6 dB | -44% with one trial counted unread (40 s); +0.3% without it |
| moderate +6 dB | +3.2% +-0.9 (1.87 / 1.93) |
| disturbed +6 dB | +2.4% +-1.4 (1.82 / 1.86) |
Eight of the 16 cells, 192 trials; stopped there because the answer was plain. The unread trial (measured, +6 dB, seed
2007) is a claim the bench could not repeat: read at 1.74 s on the full audio, not read with the audio cut 20 ms later,
read again with 100 ms more; the two runs see the same samples to the 16th decimal and part ways after the first pass.
Once in 192 trials here, never in `nb`'s 720.
Verdict: LOSS. The paper said +0.7 / +1.4 / +2.1 / +5.9% as a whole and -0.8 / +0.1 / +0.2 / +5.0% one symbol at a time for
this shape; the receiver gives -0.4 / -1.9 / -1.5 / +3.0% in white noise, at or under the one-symbol figure. The code's
loop starts from a one-symbol-at-a-time reading and every shape that carries more as a whole has more memory between
symbols, so the gain stays on paper. No constant-power shape found beats today's 8 phases with this code; nothing was
sent to the integrator. What would change it: a search that hands the code PAIRS of symbols (the `nonbin` track's group
search, not built). Write-up: `limit/shape/RESULTS.md`.

## 03:46  iterate  round 6: scales corrected to the measured best powers do not buy airtime (16 paired tuning signals a cell, seeds 1000-1015)
`limit/iterate/tune6.sh "CHANNEL SNR SINCE" iterate.nbh:NAME ...`, paired with `iterate.nbh:nb` by `pairt.py` (ddata environment). `iterate.nbh:nb` gives `nonbin.modem:nb`'s
airtimes signal for signal (white 0 dB, 16 of 16).
- v1: what goes back follows the measured best power pass by pass: weak-signal loop 1.0, 0.85, 0.85, 0.7, 0.7, then 0.6 (as built 0.8 throughout); plain loop 1.0, 0.9, 0.9, 0.85 x 4, then 0.7 (as built 1.0).
- v2: v1, and the likelihoods' power chosen in steps of 0.05 instead of 0.1 and multiplied by 0.85 from the fourth pass.
- v5: the weak-signal loop's schedule alone.
Airtime saved against `nb`, +- paired standard error (signals sooner / later):
| | white -12 (nb 7.67 s) | moderate -12 (nb 10.13 s) | white -6 (nb 3.40 s) | white 0 (nb 2.15 s) |
| v1 | +0.3 +-0.6% (2 / 1) | -0.7 +-0.4% (0 / 3) | -0.3 +-0.3% (0 / 1) | -0.3 +-0.3% (0 / 1) |
| v2 | +0.3 +-0.5% (2 / 1) | -0.8 +-0.5% (0 / 3) | -1.2 +-0.6% (0 / 4) | -0.6 +-0.4% (0 / 2) |
| v5 | +0.3 +-0.6% (2 / 1) | 10.18 s, about -0.5% | as nb by construction where no try is weak | |
Verdict: no-go for the schedules. The claims are off by more than 10% in the places the 03:30 table shows, but mostly in tries that are failing anyway, and where the fixed
powers are wrong early (first pass back, x0.8 for x1.0) the code does not care. Last variant running: the finer choice of power alone (v4).

## 03:49  iterate  round 6 closed: no-go; the last variants
v4 (only the finer choice of the power going into the code, steps of 0.05), 16 paired tuning signals a cell against `nb`: white -12: 7.65 s against 7.67 (+0.3 +-0.6%);
moderate -12: 10.16 against 10.13 (-0.3%); white -6: 3.42 against 3.40 (-0.6%); white 0: 2.16 against 2.15 (-0.5%). v5 on moderate -12: 10.18 against 10.13 (-0.5%).
Thirteen variant-cells in all: best +0.3 +-0.6%, ten on the wrong side of zero. No change to `loop_nb`; no message to the integrator; `limit/iterate/CHANGES.md` opens with
"For the 64-valued code (round 6): nothing to change". No process of this track is left running.
## 03:49  final  known runs every 60 on the 64-valued code: +1.4 to +5.8%, but kept out by the orchestrator's decision (finding)
`final_thin` against `nonbin.modem:nb_const`, seeds 2000 on, 24 pairs a cell at -12 dB and 40 above, percent gain in bit/s, 13 of the 16 cells (measured 0 and +6, disturbed +6 stopped at the decision):
-12 dB white +5.2, measured +2.1, moderate +5.8, disturbed +3.4; -6 dB +3.6, +3.5, +2.5, +1.4; 0 dB white +4.4, moderate +4.2, disturbed +2.0; +6 dB white +4.7, moderate +4.4. Mean +3.6 +-0.4, all read.
Not adopted: the finder misses most signals at -15 dB and on disturbed at -12 dB (splice, 03:22). Stays as the named variant. An opening of 10 with runs every 40 is being measured now (`final10`).


## 03:50  splice  blind finding: correction for -6 dB, and reading at the place found
Correction to 03:22: on `final_weak` (8 then 2 phases) at -6 dB on disturbed the finder got 40 (20-40), 38 (10-40), 34 (20-60), 31 (10-60) of 40, not 40 throughout. White noise at -6 dB, and 8 phases throughout on both channels: 40 of 40 as written.
Reading, 10 signals a cell (both streams; white -12, disturbed -12 and -6; `out/blind.jsonl`): every signal that was found was read. Airtime at the place found against placed exactly: 20-40 +0.2% (0.3), 10-40 -0.7% (0.6), 20-60 0.0% (0.6),
10-60 -0.4% (0.6); told a place up to 5 Hz and 5 ms wrong: +0.4 / +0.1 / +0.5 / +0.9% (0.3-0.7), all read. So the loss is all in finding. Reading was not run at -15 dB, nor in white noise at -6 dB (stopped for time).

## 03:52  nonbin  round 3: the cheaper receiver: same airtime on 16 paired signals a cell, 44-72% of the work
`limit/bench.py --modem nonbin.modem:{nb_r2,nb_cheap,nb_cheap2} --channel C --snr=S --trials 16 --seed0 9100 --out limit/nonbin/out/cheap.jsonl` (fresh seeds 9100-9115;
table by `limit/nonbin/cheap.py`). round2 = the modem as measured in round 2. cheap = bars .5 / .6 / .7; standstill by new highs (weak-signal loop: none within 4
passes; plain loop: none within 6 passes while the belief is under .7); 8 decoder rounds a pass once every code symbol has been sent (24 before). cheap2 = cheap plus the
turbo modem's bars at passes 3 and 5 (.5 / .8 / .9) inside the weak-signal loop, where tries that read had heard at least 0.99 and 1.14 by then (8 recorded reads).
| cell | settings | airtime | against round 2, paired | shorter / longer | work a trial |
| white -12 dB | round 2 | 7.64 s | | | 8.2 s |
| white -12 dB | cheap | 7.60 s | -0.6% | 3 / 1 | 6.1 s (75%) |
| white -12 dB | cheap2 | 7.60 s | -0.6% | 3 / 1 | 3.6 s (44%) |
| moderate -12 dB | round 2 | 9.58 s | | | 8.1 s |
| moderate -12 dB | cheap | 9.49 s | -0.9% | 2 / 0 | 5.5 s (68%) |
| moderate -12 dB | cheap2 | 9.49 s | -0.9% | 2 / 0 | 4.3 s (52%) |
| white -6 dB | round 2 | 3.36 s | | | 6.4 s |
| white -6 dB | cheap (= cheap2 there) | 3.36 s | 0 (16 of 16 identical) | 0 / 0 | 4.7 s (72%) |
Verdict: win; `nonbin.modem:nb` = cheap2. No airtime lost in any cell (the 4 trials that moved at -12 dB moved by one try, 3 earlier and 1 later: the 8-round
schedule changes which try reads now and then). Where the saving comes from: at -12 dB, fewer decoder rounds (a pass's own cost 51 -> 33 ms) and hopeless tries ended
at pass 3 or 5 instead of 7 to 11; at -6 dB, failed tries no longer run all 24 passes. What is left at -6 dB and up is the 24 decoder rounds a pass while part of the
code is unsent (a decoder on the merged graph would need a third of them; not built). A bug on the way: my first edit reused the name `r` in `loop_nb` and broke the
call that feeds the search (numba typing error, caught by the size runs at 03:30, fixed at 03:31; no result above was made with it).

## 03:53  referee  round 2, the new default `final` (64-valued code): peak and width as today's; cannot be built at other sizes as pinned
Pinned at 03:49: `limit/final/` modem.py sha1 dbfaff36, nb.py da96a6d2 (`limit/referee/snap2/`). `limit/referee/width2.py` -> `out/width2.txt`: 64 messages of 40 s, envelope 1.000000 throughout; density / total width 500/391 Hz cut at 5, 20 and 40 s,
`8hs2` the same; same known symbols at the same places. One message of 64 reads 516 Hz by density on its own at 5 s (`8hs2` 500 at most). Holds.
Fault: `final(32)`, `(64)`, `(256)` and `(512)` stop with an AssertionError in `final/nb.py:Code.__init__` (base 37 needs 2K divisible by 35; only 128 bytes was meant). `limit/nonbin/nb.py` as of 03:49 is mended
and sends the same samples at 128 bytes; the size trials that follow use it (`mods2.py:mended`).

## 04:02  splice  what the thinner layouts are worth on 8 phases throughout (place told, bench rules, seeds 2000-2023, 24 trials a cell, paired)
`splice.eight:o20_40`, `o10_40`, `o10_60` -> `limit/splice/out/eight.jsonl`. Gain in bit/s over today's 20-40, percent (standard error), white / measured / disturbed:
| layout | +6 dB | 0 dB | -6 dB | mean of 9 |
| 10-40 | +1.0 (.9) / +1.5 (.7) / -0.8 (1.1) | +1.8 (.6) / -0.5 (1.3) / +0.7 (1.5) | -0.7 (1.2) / -0.1 (1.1) / +0.6 (2.6) | +0.4 |
| 10-60 | +6.7 (.6) / +7.6 (1.0) / +3.5 (1.3) | +6.6 (.8) / +3.5 (1.4) / +1.4 (1.1) | +4.2 (1.1) / +3.5 (1.0) / -1.2 (2.3) | +4.0 |
All read. Not run: -12 dB, moderate, 20-60. Verdict: with today's finder only 10-40 is safe and it is worth next to nothing; the 4% of every 60 is there on this stream too, but is paid for in finding at -12 dB and below.
A finder that listens 16 s instead of 8 more than makes up for it at -12 dB (35-37 of 40 on disturbed against today's 27) and about matches today's at -15 dB in white noise (25 against 23), but on disturbed -15 dB 4 against 5; its false finds on real bands are not measured.
## 04:02  orchestrator  DECISION for the integrator: keep today's known-symbol layout in `final`
splice's last report: an opening of 10 with runs every 40 is worth only +0.4%, and every 60 breaks finding. So `final` keeps
today's layout unchanged (opening 20, runs of 5 every 40). No time need be spent measuring opening 10. Every 60 with opening 10
(+4.0% from -6 to +6 dB on 8 phases throughout, 9 cells, 24 trials) stays a named variant only, with its finding loss beside it;
it becomes usable if the finder is given a 16 s window and its false finds are checked on real recordings.


## 08:15 (29 Dec)  orchestrator  unused seeds, and what each part costs: receiver-only changes against the new code
`limit/verdict/` (`rxonly.py`, `air.jsonl`, `work.jsonl`, `RESULTS.txt`). 128 bytes, size and place told, seeds 20000-, 40 trials a cell at -12 dB, 24 at -6 and 0 dB, paired.
Gain in bit/s over `8hs2` as shipped, white / measured / moderate / disturbed at -12 dB: new give-up rule and skipping alone +2 / +4 / +3 / +11%; with the weak-signal loop
(`rxonly:rx`, today's signal on the air) +8 / +11 / +9 / +21%; `final` (64-valued code as well) +19 / +26 / +18 / +34%; `final_turbo` +13 / +26 / +15 / +28%.
At -6 dB: +1 to +2%, +1 to +9%; at 0 dB nothing beyond 2% either way. No wrong reads. The gains of seeds 2000-2039 hold.
Processor time a message against `8hs2`, one job on a quiet machine, 6 trials a cell: `rx` 1.1-1.3x at -12 dB, 1.2-1.9x at -6 and 0 dB; `final` 1.2-1.5x at -12 dB, 2.2-3.9x at -6 and 0 dB.
`final` builds at 32, 64, 128, 256 and 512 bytes, with the cheaper receiver on. Not checked for `final`: false reads at scale, mistuning. Not checked for `rx`: size unknown, as the Rust receiver has it.
