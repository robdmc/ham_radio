# Referee's report on the combined modem

The gains at -12 and -15 dB are real for 128-byte messages. "Nowhere worse than `8hs2-patient`" does not hold: 512-byte messages took 6-21% longer, and at -6 dB on fading channels the two are level.

**What was refereed.** The stream of the claim: 8 phases to 4.5 s (4.42 s as built), then 2 phases at 400 symbols/s, on a copy of `limit/final/` taken at 01:53 on 2026-12-29 (`snap/`).
`final/modem.py` was edited at 01:52, and since then `final` names another stream (filtered 8 and 4 phases first) and the claimed one is `final_weak`. Of that newer `final` only peak and width were measured here.
The integrator has since changed `final/modem.py` so that the turn follows the message size; see the last section for its check.

| check | verdict | numbers |
|---|---|---|
| 1. leak from sender to receiver | holds | samples made in one process, read in a fresh one from 0 s: 40/40 right; airtimes equal the bench's on 39/40, then 40/40 on a rerun; `8hs2-patient` 40/40 |
| 2. false reads | holds | none in 248 trials (200 of noise alone); wrong words pass the checksum at the chance rate |
| 3. peak and width | holds | envelope 1.000000 over 64 whole streams; 500/391 Hz at 5 s, 484/406 at 20 and 40 s; `8hs2` 500/391 |
| 4. off-centre signals | holds, on 8 pairs a cell instead of 24 | gain at -12 dB 8.8-10.3% off centre, 8.6-8.8% on centre |
| 5. fresh seeds | gains hold; "nowhere worse" not shown | 31 pairs a cell instead of 40, table below |
| 6. other sizes | **fails at 512 bytes** | +20.8% ±1.8 airtime at 0 dB, +6.3% ±1.3 at -6 dB |

## Faults

1. **The turn to 2 phases came at a fixed 4.5 s whatever the message size** (`final/modem.py:SWITCHES["splice"]` in the pinned copy). A 512-byte message at 0 dB needs 8 s, so everything after 4.4 s went out in the slower alphabet.
   With the turn at `4.5 * (8*size + 24) / 1048` s (`mods.py:scaled`) the loss is gone. The `opening` plan had fixed times too; not run.
2. **Marginal trials are not exactly repeatable.** numba's code gives slightly different last digits when just compiled than when loaded from its cache (fastmath).
   One read in 40, which succeeds on the last allowed pass, moved from 3.04 to 3.19 s. No effect on the averages, but "the same airtime" checks can fail by one try for this reason.

## Fresh seeds (128 bytes, seeds 9000-9030, paired; all read, none wrong)

| cell | bit/s, claimed | bit/s, `8hs2` | airtime against `8hs2` | against `8hs2-patient` | shorter / longer than patient |
|---|---|---|---|---|---|
| white -15 dB | 75 | 60 | -20.1% ±2.0 | -14.8% ±0.8 | 31 / 0 |
| white -12 dB | 132 | 116 | -11.8% ±1.0 | -10.1% ±1.0 | 29 / 0 |
| white -6 dB | 303 | 298 | -1.7% ±0.4 | -0.8% ±0.3 | 5 / 0 |
| white 0 dB | 484 | 483 | -0.3% ±0.2 | -0.3% ±0.2 | 2 / 0 |
| measured -12 dB | 106 | 91 | -14.3% ±1.8 | -10.3% ±1.3 | 28 / 1 |
| measured -6 dB | 242 | 239 | -0.9% ±1.1 | -0.7% ±1.1 | 8 / 8 |
| measured 0 dB | 392 | 390 | -0.4% ±0.5 | -0.2% ±0.4 | 3 / 1 |
| disturbed -12 dB | 99 | 79 | -19.6% ±3.2 | -11.7% ±1.0 | 29 / 2 |
| disturbed -6 dB | 219 | 221 | +0.6% ±0.8 | +1.2% ±0.8 | 6 / 14 |
| disturbed 0 dB (30) | 412 | 406 | -1.4% ±0.4 | -0.9% ±0.4 | 5 / 0 |

The integrator's own fresh run gave +1.0% ±0.6 on `moderate` at -6 dB. Together: no gain at -6 dB on fading, and perhaps 1% lost. Part of the gain over `8hs2` comes only from dropping its old give-up rule;
the last two columns leave that out. The bench's second decoding at the claimed airtime was skipped here; it ran in check 1 (80 trials) and found nothing.

## Other sizes (white noise, 8 pairs a cell, airtime against `8hs2-patient`; all read)

| message, SNR | claimed | turn scaled with size |
|---|---|---|
| 32 bytes, -12 dB | -4.2% ±2.4 | -10.3% ±2.7 |
| 32 bytes, -6 dB | -0.7% ±0.7 | -0.7% ±0.7 |
| 512 bytes, -6 dB | +6.3% ±1.3 | -0.6% ±0.6 |
| 512 bytes, 0 dB | +20.8% ±1.8 | -0.6% ±0.6 |

## Off centre (8 pairs a cell; white and disturbed, -12 and -6 dB; range over the four cells of the change against the same modem on centre)

| shift | claimed | `8hs2-patient` |
|---|---|---|
| 5 Hz and 5 ms together | -0.3 to +1.2% | 0 to +2.4% |
| 2 Hz and 1 ms together | 0 to +1.0% | 0 to +1.9% |
| drift of 0.1 Hz/s | -1.2 to +3.5% | +1.6 to +5.4% |

## False reads

| what was fed (trials: claimed, `8hs2`) | bodies returned | different words checked per trial: claimed, `8hs2` | reckoned false reads per trial: claimed, `8hs2` |
|---|---|---|---|
| noise, 20-40 s; `8hs2` 20 s (200, 40) | 0, 0 | 40, 62 | 2.4e-6, 3.7e-6 |
| signal that stops too early, then noise (24, 24) | 0, 0 | 71, 62 | 4.2e-6, 3.7e-6 |
| strong 32-byte message read as 128 bytes (24, 24) | 0, 0 | 358, 52 | 2.1e-5, 3.1e-6 |

The last column is words checked over 2^24, not something seen. What supports it: over 18304 wrong words of the claimed modem, 8 checksum bits agreed by luck 60 and 67 times (71.5 expected) and 12 bits 4 times (4.5 expected).
Per try on noise: 1.1e-7. The extra passes cost up to 7 times more checks only when a strong signal cannot be read.

## Peak and width

Density / total power, project's rule: 8-phase part 500/391 Hz, 2-phase part 484/406, across the join 484/391. One message of 64 cut at 5 s reads 516 Hz by density on its own; `8hs2` reads 500 at most.
The newer `final`: 484/391 Hz at 5 s, 438/375 at 40 s; not constant power: peak/average 0.90 dB over the first 4.45 s, 0.09 dB over 40 s.

## Not tested

The newer `final` beyond peak, width and the size trials of the last section; `moderate` and `quiet`; 5 Hz and 5 ms separately; interference; clock-rate error; sizes other than 32, 128 and 512 bytes, and those two on white noise only.

Files: `mods.py` (the pinned modems), `leak.py`, `since.py`, `repeat.py`, `jobs.py`, `width.py`, `tally.py`; results in `out/`.

## Added 03:16: the mend, checked

`limit/referee/mended.py`, live `limit/final/modem.py` (sha1 62cf5b8a), white noise, seeds 9000-9007, 8 pairs a cell, airtime against `8hs2-patient`; all read, none wrong, no false airtime claims.
`final_weak`: same airtime as the referee's scaled version on 32/32 trials, so the fault at 512 bytes is gone (512 bytes -0.6% at 0 and -6 dB; 32 bytes -10.3% at -12, -0.7% at -6 dB).
`final`: 512 bytes -8.1% at 0 dB (8 shorter / 0 longer), +2.6% at -6 dB (2/6); 32 bytes +2.0% at -12 dB (3/5), -2.9% at -6 dB (5/3).
