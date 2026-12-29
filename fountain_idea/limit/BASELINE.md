# Baseline: how this modem is judged on HF, and where it stands

Read `limit/CONTEXT.md` first. Benchmark: `limit/bench.py` (usage at its top). Numbers below: 2026-12-28, 40 trials a cell, seeds 2000-2039.

## The answer

Today's modem delivers 39-50% of Shannon in white noise from -15 to -3 dB, falling to 34% at 0 dB, and 31-42% of the fading Shannon figure on HF paths.
Fading costs 23-36% of the white-noise rate at -12 dB, 23-32% at -6 dB and 16-20% at 0 dB.

## Command

    uv run --with numba --with numpy --with scipy python limit/bench.py --modem 8hs2 --channel awgn,measured,quiet,moderate,disturbed --snr=-12,-6,0 --trials 8 --jobs 2

Your modem: `--modem mytrack.mymodem:factory`, with `factory(size)` in `limit/mytrack/mymodem.py`. Built in: `8hs2` (as shipped) and
`8hs2-patient` (give-up rule off). Tune on `--seed0 1000` (the default) and report on another seed0; 2000 matches the table below, so results pair
trial by trial. `limit/bench_runs/baseline.jsonl` holds every trial (modem, channel, snr, seed0, each[].airtime, .limit).

## Channels

| name | what | source | typical? |
|---|---|---|---|
| awgn | steady path, white noise | - | the reference |
| measured | 111 paths on 23 links, measured from decoded signals | the project's `explore/paths.py:replay` + `paths.npz` | yes: the project's main path |
| quiet | two equal Rayleigh paths, 0.5 ms, 0.1 Hz | standard two-path setting, not used by the project | calm |
| moderate | 1 ms, 0.5 Hz | same | about the library's median fading |
| disturbed | 2 ms, 1 Hz | same model as the project's "simulated" path, `explore/datac.py:fade` | harsh side; one ocean link looked like it |

- Library medians (10-90%): fading 0.6 Hz (0.35-1.1), swing 10 dB (5-18), delay spread 0.9 ms (0.3-1.7), unevenness across the band 6 dB (1.7-14)
  [2026-12-26.63767464]. Against the time station WWV it is realistic, slightly kind; "simulated" is harsher than both [2026-12-26.63767809].
- Project rule: a winner must lead on both measured and simulated paths, compared within one run [2026-12-26.63768127]. So: `measured` and `disturbed`.
- Differences from the project's test bed (`explore/compare.py`): it adds signals to real band recordings (interference, crashes, SNR against the
  band's median noise) with up to 5 Hz and 5 ms of misplacement. The bench has white noise and exact placement. Do not compare the two sets of numbers.
- `measured` scales each path to mean gain 1 (as the project's `even`), so slow drift between messages (3.4 dB, `paths.py:slow`) is left out. The two-path
  channels have mean gain 1 over the ensemble, so one message can sit in a fade throughout.

## Three yardsticks

1. **white**: `500 log2(1 + 6 snr)` at the mean SNR. No fading channel reaches it.
2. **ergodic**: the same averaged over the fading. For two-path channels it equals the project's "Shannon" column: 354 / 561 / 1171 bit/s at -9 / -6 / 0 dB
   [2026-12-26.55806995].
3. **path**: airtime the limit needs on the very paths drawn, over airtime taken. The fairest with few trials and on `quiet`, where luck dominates.

The project's own "ceiling" is none of these: it is the most that a given signal can carry under fading, path known, ideal code
(`explore/ceilings/memory.py`). For 8hs2: 344 / 550 / 768 bit/s at -6 / 0 / 10 dB, i.e. 61% / 47% of ergodic at -6 / 0 dB
[2026-12-26.65552045]. So at 0 dB about four fifths of the gap is the signal itself, not the receiver.

## Baseline, 8hs2 as shipped (128 bytes, constant power, peak/average 0 dB)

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

An unread trial counts as 40 s. No wrong answers and no false airtime claims in any cell. White noise agrees with CONTEXT.md: its runner
(`scratch/real3.py -15 5 10 8hs2 thrift`) gives 17.56 s again, digit for digit.

**Give-up rule off (`8hs2-patient`), same 40 trials:** never later on any trial. Mean airtime saved: awgn -15 dB 10%, -12 dB 3%; at -12 dB quiet 12%,
disturbed 12%, moderate 3%, measured 2%; about 1% at -6 dB. Most of it is a few trials that otherwise run on to 20-40 s; medians move 0-5%.
Compute rises about 1.3-1.9 times. Use `8hs2-patient` as the bar when your own receiver has no such rule.

## Earlier results on fading paths (project log; other test bed, older receiver)

- Useful bit/s, 128 bytes, measured / simulated-even, 54 frames a cell: -6 dB 208/194, -3 260/256, 0 307/317, 3 381/388, 6 462/489, 10 526/561
  [2026-12-26.68397477]. Best rival at equal peak power, measured: about 61 at -6 dB [2026-12-26.65334788], 174 at 0 dB [2026-12-26.63782325].
- 32 bytes: 38 bit/s at -15 dB, 53 at -12, 83 at -9 [2026-12-26.67304580].
- Two echoes 2 ms apart at -9 dB: fine at 1 Hz, slower at 2, 4 Hz fails on 256 bytes, 8 Hz fails altogether. One message per condition [2026-12-28.13002499].

## How the receiver copes (`explore/cpm.py`)

- Tuning and timing (`tune`): from the known runs, +-6.5 Hz in 0.25 Hz steps, -6 to +17 ms; one value for the whole message. Drift is left to the path fit.
- Path (`listen`, `gmsk.fit_path`): five copies 1.25 ms apart (+-2.5 ms), changing smoothly, refitted on every loop with what the decoder believes. All five
  are inside the 512-history search, so echoes up to about +-2.5 ms are used, and anything later is noise to it.
- Noise level is tracked over time; the path's own uncertainty is added to it. `notch` removes narrow interference (on by default; idle in the bench).

## Compute

One full receive takes 1-6 s of one core (0 to -12 dB; 8 s at -15 dB with the rule off). The check of the claimed airtime adds about one try. Wall time for
8 trials x 12 fading cells on 3 cores: 1.7 min on an idle machine, 2-3 times that with the other tracks running.

## Gotchas

- Few trials mislead on fading: 8 trials gave moderate -12 dB as 68 bit/s, 40 gave 89. Compare modems trial by trial on the same seed0, and look at `path`.
- White noise at -15 dB needs 40 trials too: about 1 in 13 runs on to about 30 s and moves the mean.
- Airtime comes in 5% steps (`Cpm.tries`), so gains under 5% show only in the mean over many trials.
- Results from before 2026-12-28 21:11 used an older receiver and are not a baseline [2026-12-29.07918268].
- "Strict / loose" and "suspect wideband results" in `state.yaml` concern the Codec2 work in `handoff/`, not this modem. `handoff/sim` was not used.
- Width figures: 500 Hz on real frames, 484 on random symbols; there is no room to widen [2026-12-29.03472388].
- Weakest spot on real paths: uneven ones with long echoes. Seed 2037 (delay spread 1.9 ms, 24 dB uneven) takes 10.30 s at -6 dB, 13% of `path`, and is
  unread at -12 dB. Short echo reach is not the cause: doubling it to +-5 ms leaves this seed no better, and gains 2-3% on `measured` (TRIALS.md).
- Not covered by the bench: interference, mistuning, clock error, slow drift between messages, blind finding.
