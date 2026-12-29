# Coding and signalling theory: what we could build tonight

Ranked by expected gain per hour of building, for ~1048 information bits.
How far to trust a number:
- **[text]** read in the paper's text or tables. **[fig]** read by eye off a plot, good to about +-0.05 dB.
- **[abs]** seen only in an abstract or search excerpt, full text not read.
- **[calc]** worked out here from the paper's formulas or from CONTEXT.md. **[inf]** my inference, untested.
Nothing here has been run on our signal. S-numbers are sources, listed at the end. `Es/N0 = SNR(3 kHz) + 10.5 dB` at 266.67 symbols/s.

## The answer in one table
| # | Technique | Where it helps | Expected gain | Effort |
|---|---|---|---|---|
| 1 | Codes over 64-valued symbols (= 2 phases), extended by random multiplication | all, most below -9 dB | 0.3 dB over a turbo code at 1024 bits, plus part of the 18-37% bit-at-a-time loss | medium |
| 2 | More parity below rate 1/5 instead of repeats | below about -12 dB | up to 4.4% airtime (rate 1/7), 7.7% (1/10), 10.3% (1/15) | small |
| 3 | 4 phases, h = 1/4, for weak listeners | below about -8 dB | halves or better the bit-at-a-time loss; also the published best shape there | small |
| 4 | Irregular repetition matched to the search's measured curve | below -9 dB | thresholds 0.1-0.15 dB from capacity in theory; 1000-bit loss comes on top | medium |
| 5 | Search that carries phase uncertainty, fewer known symbols | all | about 9% (overhead 12.7% to 5%); published phase-tracking loss 0.25 dB without pilots | medium |
| 6 | Quaternary code directly on quaternary symbols, no bit shuffle | -12 to -3 dB | 0.5 dB at 1024 bits (h = 1/2) | medium |
| 7 | Protograph (raptor-like) code family | rates 1/3 to 0.8 | no floor, but not better than turbo at the weak end | medium |
| 8 | Spinal (tree) code | above about 0 dB | beats rateless rivals by 12-21%, unproven at low rate | large |

Gains do not add: 1, 3, 4 and 6 all attack the same loss (what the bit-at-a-time reading throws away).

## Floor: what is left to win from the code alone [calc]
Binary signalling in white noise, normal approximation, k = 1048 (1024 + 24 checksum):

| rate | capacity limit Eb/N0 | needed, 10% failures | needed, 1% failures | extra airtime if rate 1/5 is repeated down to here |
|---|---|---|---|---|
| 1/2 | +0.19 dB | +0.45 | +0.69 | - |
| 1/3 | -0.50 | -0.23 | 0.00 | - |
| 1/5 | -0.96 | -0.70 | -0.46 | 0 |
| 1/7 | -1.15 | -0.89 | -0.65 | 4.4% |
| 1/10 | -1.29 | -1.02 | -0.79 | 7.7% |
| 1/15 | -1.39 | -1.13 | -0.89 | 10.3% |
| 1/30 | -1.49 | -1.23 | -0.99 | 12.9% |

- Being only 1000 bits long costs 0.26 dB at 10% failures (0.49 dB at 256 bits, 0.14 dB at 4120). No code recovers it.
- Published 16-state turbo codes sit a steady 0.7 dB above the sphere-packing bound for k >= 1024, 0.9 dB at 512,
  1.05 dB at 256, at 1e-4 failures [text, S1]. That 0.7 dB (about 17% airtime) is the most a better code can win.
- At k = 1024, 1e-4 failures: rate 1/3 +0.98, 1/4 +0.78, 1/6 +0.55 dB [fig, S1 fig. 11].

## 1. Codes over 64- or 256-valued symbols, extended by "multiplicative repetition"
**What.** A very sparse parity-check code whose symbols are 6 (or 8) bits. Rate 1/3 mother code; every further
symbol sent is an old one multiplied by a fresh random non-zero field element. It is endless by construction, the
decoder graph stays the mother code's, and unlike bit repetition the repeats really do add coding gain.

**Reported (k = 1024, GF(256), binary signalling)** [fig, S2 figs. 8, 9, 11]:

| rate | 50% failures | 10% | 1% | 0.01% | threshold (long) |
|---|---|---|---|---|---|
| 1/3 | - | +0.17 | +0.4 | +0.7 | -0.21 |
| 1/6 | -0.62 | -0.35 | -0.1 | +0.25 | -0.70 |
| 1/18 (1/21 for the 50% entry) | -0.92 | -0.6 | -0.3 | 0.0 | about -1.05 |

The 1/6 code beats the 16-state 1/6 turbo code by about 0.3 dB at 1e-4 (+0.25 against +0.55), and equals or beats the
binary low-rate parity-check codes shown beside it (multi-edge and accumulate-repeat-accumulate, both rate 1/6).

**Why it fits us** [inf]. GF(64) = 6 bits = exactly two consecutive 8-phase symbols (three 4-phase ones). The search
can hand over a probability for each of the 64 *pairs* of phases instead of six separate bits, so what the bits of a
symbol know about each other is kept: at -15 dB the symbol reading is 0.370 against 0.313 bits (+18%), and a pair
recovers part of the way from there to 0.429. No outer loop between search and decoder is needed for that part.

**Recipe.**
1. K = 175 GF(64) symbols (1050 bits); N = 525 code symbols; M = 350 checks. Every code symbol in exactly 2 checks,
   every check on exactly 3 symbols. Build with progressive edge growth to maximise the shortest loop. (Best field on the
   erasure channel: 6 bits with no repeats, about 8 bits beyond two repeats, so GF(64) may give up a little.)
2. Edge weights: random non-zero elements at first. The paper optimises them per check (its ref. 15); try random first.
3. Stream: code symbols 1..525 in random order, then endless passes of `r * x_v`, r random in GF(64) minus {0, 1}.
   Each pass gets its own order. Both ends derive r and the orders from the seed.
4. Receiver: for each code symbol multiply together (add logs of) the 64-entry likelihoods of all its copies, after
   permuting each by its r. Then ordinary belief propagation on the mother graph; checks by Walsh-Hadamard
   transform over the 6 bits: permute by h, transform (64-point), multiply, transform back. 50-100 rounds.
   Cost per round: 1050 edges x 2 transforms x 384 additions = about a million operations. Cheap in numba.
5. Pair likelihood from the search: sum path scores that agree on both phases of the pair (needs 64 bins per
   pair, not 8 per symbol). First version: product of the two per-symbol likelihoods; second: the joint one.
6. Interleave **pairs**, not bits: 525 separately placed units per pass.

**Weak spot.** Above rate 1/3 it must be punctured; the paper's rate 1/2 at 1024 bits needs +0.9 dB for 10%
failures [fig], about 0.45 dB from the floor, and nothing is shown at 0.7-0.9. Keep the turbo code for strong signals
or start from a degree (2,4), rate 1/2 mother.

## 2. Low-rate turbo codes: which parities to add
**What.** Today below rate 1/5 the stream only repeats. New parity streams from the same encoders are free.

**Key fact** [text, S3 theorem and tables 5, 6; calc]. With a primitive feedback polynomial of memory m, one parity
adds at most `2^(m-1) + 2` to the weight of the worst two-ones input: 6 for 8 states, 10 for 16 states. With
8 states only three numerators reach it: 17, 15 **and 11**. We use 15 and 17, so exactly one good one is left.

| states | feedback | numerators | weight from two ones | from three ones | min |
|---|---|---|---|---|---|
| 8, rate 1/3 (ours) | 13 | 17, 15 | 14 | 10 | 10 |
| 8, rate 1/4 | 13 | 17, 15, **11** | 20 | 12 | 12 |
| 16, rate 1/3 | 23 | 33, 37 | 22 | 12 | 10 |
| 16, rate 1/4 | 23 | 35, 27, 37 | 32 | 16 | 14 |
| 16, rate 1/8 | 23 | 21, 25, 27, 31, 33, 35, 37 | two of these make a rate 1/15 turbo: 142 | 39 | 39 |

(Octal, as the paper writes them. Our feedback 1 + D^2 + D^3 is its "13"; 11 = 1 + D^3.)

**Recipe, smallest first.**
- *10 minutes:* add numerator 11 to both encoders: rate 1/7 mother, 7k bits. Order: as now to 5k, then the two new
  streams shuffled together, then repeats. Worth at most 4.4% at rate 1/7 or below. No change for strong signals.
- *Next:* a third 8-state encoder on a second independent shuffle, parities 15, 17, 11: rate 1/10, up to 7.7%.
- *Or* 16 states, feedback 23, all seven numerators, rate 1/15: up to 10.3%. Standard rate-1/6 split (deep-space
  standard): feedback 23 (10011), first encoder 37, 35, 27 (11111, 11101, 10111), second 33, 37 [text, S1].
- Keep repeats uniform afterwards: spreading repeats evenly over all bits beats repeating a subset [inf].
- A patent reports a rate-1/6 design 0.4 dB better than a classical rate 1/7 at 10,000 bits by maximising the
  weights from three or more ones, not just two [abs, S4]; its polynomials were not recovered.

**Ruled out for tonight:** Hadamard-type codes (turbo-, zigzag-, parity-check-). Their headline -1.17 to -1.24 dB at
rate 0.05 is with **65,536** information bits [text, S5]; with z = 128 instead of 16,384-fold lifting the same family
degrades from -1.24 to -0.85 dB. No result found near 1000 bits.

## 3. Best constant-envelope shapes by signal strength
**Published search over all formats** (alphabet 2/4/8, h = 1/P, length L; best capacity per hertz at the 99% power
bandwidth, raised-cosine pulse) [text, S6 tables I, II]. Our half-sine-over-2 is close to raised-cosine L = 2.

| Es/N0 | our SNR | best at modest complexity (<= 64) | bit/s/Hz | best at any complexity | bit/s/Hz |
|---|---|---|---|---|---|
| 0 dB | -10.5 | 4-ary, h = 1/4, L = 2 | 0.86 | 4-ary, h = 1/3, L = 3 | 0.89 |
| 2 | -8.5 | 4-ary, h = 1/4, L = 2 | 1.09 | 4-ary, h = 1/3, L = 3 | 1.13 |
| 5 | -5.5 | 4-ary, h = 1/5, L = 2 | 1.39 | 4-ary, h = 1/4, L = 4 | 1.50 |
| 7.5 | -3 | 4-ary, h = 1/5, L = 2 | 1.62 | **8-ary, h = 1/8, L = 2 (ours)** | 1.76 |
| 10 | -0.5 | 4-ary, h = 1/7, L = 2 | 1.85 | 8-ary, h = 1/9, L = 2 | 2.04 |
| 15 | +4.5 | 4-ary, h = 1/8, L = 2 | 2.28 | 4-ary, h = 1/8, L = 3 | 2.65 |

- Today's format is the table's best (given a search this large) from about -6 to -2 dB. The 4-phase variant already
  tried (h = 1/4, same pulse length) is the modest-complexity best from -10.5 to -6 dB; h = 1/3, L = 3 adds only 3-4%.
- **Above 0 dB, longer pulses win**: 4-ary h = 1/6 to 1/8 with L = 3 and a faster symbol rate, 16% over L = 2 at +4.5.
- Caveat: these rank by 99% power bandwidth. Ours is a 26 dB rule, which punishes slow sidelobes differently;
  re-rank with the project's `shape` before believing a few-percent difference.
- Table stops at Es/N0 = 0; below -10.5 dB it is extrapolation. Smaller alphabets are favoured as SNR falls.

**Is constant envelope the right constraint?** Yes at our operating points.
- For a peak-limited two-dimensional channel (one sample at a time), constant amplitude with uniform phase is *exactly*
  optimal up to a peak SNR of 7.8 dB [abs, S7]. In 500 Hz that is about **0 dB in our 3 kHz units** [calc]. The result
  ignores the band limit between samples, so treat the crossover as indicative.
- For the peak-limited *and* band-limited channel at high SNR the peak limit costs about 6 dB (bound: 0.285 power
  factor, 5.5 dB, for bandpass), and the authors say no practical modulation is known that gets near the bound [text, S8].
  They also recall that at very low SNR the loss vanishes.
- So varying-envelope shapes are only worth trying above about 0 dB, and must beat their own peak-to-average ratio.
  Lead: repeated-and-offset quadrature keying reports about 2 dB peak-to-average [abs, S9]: too much below 0 dB.

## 4. Search and decoder working together: labels, irregular outer code
**Labels: two opposite optima** [text, S6 section V-VI].
- *One pass, no loop:* the best labelling makes the phase itself carry a Gray label, i.e. tone = difference of successive
  labels. **That is what we do already**, so a label search for one-pass use is a dead end. The gain over ordinary
  labels was about 1.4 dB for a binary format; for larger alphabets a gap to full capacity remains.
- *With a loop:* that same labelling is wrong. A single flipped bit changes only a short stretch of signal, so the
  loop has no interleaver gain and stops short. Loops need the *recursive* form: label the **tone** (natural binary),
  let phase accumulate. With 9840 bits, looped schemes won by about 1 dB at 1.5 bit/s/Hz; at 1 bit/s/Hz they lost
  0.5 dB (rectangular pulse) or won 0.3 dB (raised cosine). So at low rate the one-pass system is competitive.
- *Mixed ("doping"):* use the recursive label for 1 symbol in P and Gray for the rest; P tunes the curve [abs, S10].

**Bound on what a label costs at low SNR** [text, S11 table I]. Memoryless 8-phase Gray read bit by bit needs at least
-0.90 dB against -1.59: a permanent 0.69 dB (17%) loss. 4-phase Gray loses nothing. Set-partition 8-phase loses 3.7 dB
in one pass. This is why 4 phases should win at the weak end with no loop at all.

**Outer code at ~1000 bits** [text, S12]. 4-ary, raised cosine L = 2, h = 1/2, rate 1/2 outer convolutional, k = 1024, 12 rounds:
- Shuffle whole 4-valued symbols, not bits; natural labels; outer code (53, 75) octal (32 states); swap the two bits
  inside each symbol. 0.5 dB better than the best bit-shuffled version at 1e-5. Threshold 0.055 dB (against 0.4 for (7, 5)).
- With bit shuffling: Gray labels and the plain (7, 5) code are best. For h = 1/4, (7, 5) is best either way. So at our
  small h: 4-state outer codes, not strong ones.

**Irregular repetition: how to fit it to our curve.** Design by linear programme [text, S13], thresholds 0.151 dB from
capacity at rate 0.10, 0.096 at 0.20, 0.081 at 0.30 (long codes; grouping a = 2, 3, 4; mean repeats 17.8, 11.9, 9.3).
1. Measure the search's curve `T(x)`: feed true bits with Gaussian soft values of information x, record the information
   out. Do it at -15, -12, -9 with the actual label.
2. `J(s) = (1 - 2^(-0.3073 s^1.787))^1.1064` turns soft-value spread into information; J^-1 inverts it.
3. A bit sent d times returns `R_d(y) = J(sqrt(d-1) * J^-1(y))`. Choose edge fractions `l_d >= 0`, sum 1, to maximise
   the rate, i.e. `sum l_d / d`, subject to `sum l_d * R_d(T(x)) >= x + 0.01` on a grid of x from 0 to 0.99.
4. Allow d in {2, 3, 4, 6, 8, 11, 16, 25, 36}. **Cap the largest near 36 at 1000 bits**; the published optima use 100.
5. If `T(0)` is near 0 nothing starts: add doping. If `T(1)` < 1 (our Gray label) leave an accumulator or the
   existing turbo code outside to clean up; use the irregular repeats only as a pre-shaping layer.
Ready-made, systematic, rate 1/3, accumulator inside, a = 4, largest repeat only 28: 2:.054485 3:.104315 6:.126755 10:.229816
11:.016484 27:.450302 28:.017842; threshold -0.371 dB, limit -0.495 [text, S21; sum and rate rechecked here].
The area under `T` is the whole-signal capacity, so the full prize at -15 dB is 37% (8 phases) or 14% (4 phases).
At 1000 bits a tight fit fails often: aim for an open tunnel, not a closed one [inf].

**Evidence that joint design pays at N = 1024:** a parity-check code designed for a telemetry continuous-phase signal gained
over 2 dB from the loop, at rate 2/3 [text, S14]. High rate, and different signal: direction only.

## 5. Fewer known symbols
**What.** Put the unknown phase inside the search as an extra state instead of fitting it from pilots.

**Reported** [text, S15]. Serial continuous-phase schemes, (5, 7) outer code, shuffle 2048, 10 rounds, phase wandering
5 degrees rms *per symbol*, **no pilots**: loss 0.25 dB with a quantised phase, 0.5 dB with the cheap parametric form.
Quantised-phase rule: at least 8 levels per phase state (D = 8p); D = 16 was enough for their h = 1/2 case.
For ordinary coded phase keying the same group finds [text, S16]:
- With no pilots at all a memoryless-modulation loop never starts: pilots act as doping. Our signal has memory plus
  absolute labels, so a *few* are still needed to settle which of the 8 rotations is right.
- 1 pilot in 20 (5%) was their standard setting under strong phase noise. With bursty pilots, a milder phase-noise
  model and 64,800-bit codes the loss was under 0.1 dB.
- Spread single pilots or bursts perform alike with the parametric method, but not with a Kalman smoother.

**Recipe.**
1. *Now:* keep the opening; widen the runs from every 40 symbols to 80, then 160. After each decoder pass refit the
   channel with every symbol weighted by its believed value (soft symbol mean), leaving out that symbol's own evidence.
2. *Then:* phase as a state. 64 levels for 8 phases (8 per 45 degrees); between symbols let it move to itself or
   either neighbour with probability from the measured fading rate; forwards-backwards over (signal state x level).
3. Per-survivor cheap form: each survivor keeps `q <- a q + (1 - a) r conj(s)`; a is the memory. Loss in
   steady phase, uncoded: 0 dB at a = 1, 0.45-0.75 at 0.875, 0.65-1.6 at 0.75. Use the largest a that fading allows [text, S17].
4. On HF both amplitude and phase fade: use the complex-gain version, not phase only [inf].
Prize: going from 12.7% to 5% gives about 9% more rate (0.95/0.873), before any estimation loss.

## 6. One stream over 20 dB: cost of "works at any prefix"
- Raptor-like parity-check families: threshold within 0.135-0.164 dB of capacity at **every** rate from 8/19 to 1/4
  [text, S18 table IV]. So any-prefix costs under about 0.1 dB in principle; the 1000-bit penalty dominates.
- At k = 1024, a rate-compatible family from 4/5 to 1/3 has thresholds 0.29-0.53 dB off; no floor to 1e-6 [text, S19].
  Structure: high-rate core with one punctured high-degree column; each new row = 1 new parity bit + 1 or 2 edges to the
  punctured column + at least one more edge, each 0/1. Lift by 4, then 32. 200 rounds. For short blocks *fewer* edges to
  the punctured column work better although the threshold is worse.
- At k = 192 raptor-like codes were *worse* than punctured turbo codes at low SNR, better only at high SNR [text, S18].
- Spinal codes, 256-1024 bits, k = 4, beam 256: nearest to capacity of the rateless codes tried from -5 to 35 dB; rate +20% over a
  raptor code below 10 dB, +12% at 10-20, +21% above 20 [text, S20]. Those rivals were weak at 1000 bits.
  Its tree decoder could merge with our phase search (one search over message and phase together): an interesting
  gamble above 0 dB, but at 0.1-0.5 bits per symbol a beam of 256 must hold tens of symbols of doubt [inf]. Not tonight.
- Rate-compatible polar codes: nothing usable found for 1000 bits over 20 dB with an any-prefix rule.

## If we could build only three things
1. **4 phases at the weak end plus parity 11 (rate 1/7).** Under an hour together; the published best shape there, no
   label loss at low SNR, and up to 4.4% from the code. Baseline for everything else.
2. **GF(64) mother code, rate 1/3, with random-multiplier repeats, fed by pair likelihoods from the search.** The one
   technique with published 1024-bit results better than turbo at rate 1/6 and below, and it removes the bit-at-a-time loss.
3. **Phase or gain state in the search, with known symbols cut from 12.7% to about 5%.** Helps at every signal strength.

## Sources
- S1 Dolinar, Divsalar, Pollara, "Code Performance as a Function of Block Size", TMO PR 42-133, 1998. https://ipnpr.jpl.nasa.gov/progress_report/42-133/133K.pdf
- S2 Kasai, Declercq, Poulliat, Sakaniwa, "Multiplicatively Repeated Non-Binary LDPC Codes". https://arxiv.org/pdf/1004.5367
- S3 Divsalar, Pollara, "On the Design of Turbo Codes", TDA PR 42-123, 1995. https://ntrs.nasa.gov/api/citations/19960009524/downloads/19960009524.pdf
- S4 US patent 8,140,946, low-rate turbo codes. https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/8140946
- S5 Zhang, Lau, Sham, spatially coupled protograph Hadamard codes. https://arxiv.org/pdf/2109.14210
- S6 Perotti, Tarable, Benedetto, Montorsi, "Capacity-achieving CPM schemes". https://arxiv.org/pdf/0806.2198
- S7 Shamai, Bar-David, peak-power-limited quadrature Gaussian channels, 1995 (abstract). https://scilit.com/publications/313f93ed0506870c496b9711bfa55f97
- S8 Peleg, Shamai, "On the Capacity of the Peak Limited and Band Limited Channel", 2024. https://arxiv.org/pdf/2410.04912
- S9 "Repeated-and-Offset QPSK", 2025 (excerpt). https://arxiv.org/pdf/2510.11445
- S10 Bit-interleaved modulation with doping (excerpts). https://link.springer.com/article/10.1186/1687-1499-2012-40 and https://link.springer.com/doi/10.1186/1687-1499-2014-31
- S11 Martinez, Guillen i Fabregas, Caire, Willems, "BICM in the Wideband Regime". https://arxiv.org/pdf/0710.4046
- S12 Ning, Fu, serially concatenated CPM with symbol-wise interleaving, 2009. https://www.eng.newcastle.edu.au/~mf140/home/Papers/CPM_Comms_Letters.pdf
- S13 Guemghar, thesis on irregular repeat-accumulate codes, 2004, tables 3.1-3.4. https://eurecom.fr/publication/1329/download/cm-guemso-040229.pdf
- S14 LDPC codes for IRIG-106 waveforms via random puncturing, 2024. https://arxiv.org/pdf/2410.05844
- S15 Barbieri, Colavolpe, soft-output detection of CPM with phase noise. https://www.tlc.unipr.it/colavolpe/confs/c5.pdf
- S16 Colavolpe, Barbieri, Caire, "Algorithms for Iterative Decoding in the Presence of Strong Phase Noise", 2005. https://www.tlc.unipr.it/colavolpe/papers/j26.pdf
- S17 Syed, thesis, noncoherent detectors for SOQPSK and GMSK. https://www.ittc.ku.edu/research/thesis/documents/Afzal_Syed_thesis.pdf
- S18 Chen, Vakilinia, Divsalar, Wesel, "Protograph-Based Raptor-Like LDPC Codes". https://arxiv.org/pdf/1403.2111
- S19 Nguyen, Nosratinia, "Rate-Compatible Short-Length Protograph LDPC Codes". https://arxiv.org/pdf/1302.5166
- S20 Perry et al., "Spinal Codes", SIGCOMM 2012. https://www.cs.princeton.edu/courses/archive/spring21/cos563/papers/spinal.pdf
- S21 US patent 7,421,032, serial concatenation of interleaved convolutional codes. https://patents.google.com/patent/US7421032

Not recovered: the 2014 protograph design paper for coded continuous-phase signals (both copies failed), and the
polynomials in S4. Delayed bit-interleaving was found (0.5-0.7 dB for 16/64-QAM) but not checked for 8 phases.
