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
