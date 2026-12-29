# What the combined modem is worth

Written by `limit/final/grid.py`, 2026-12-29 00:27. `limit/bench.py`, 40 trials a cell, seeds 2000-2039, 128 bytes, no padding. Bit/s counts the 1024 message bits over all airtime.
Change in airtime, ± standard error, trial by trial against today's modem as built (`8hs2`) and with its give-up rule off (`8hs2-patient`); in brackets trials shorter / longer. Work: seconds of processor time a trial on a shared machine, from the Shannon airtime on; rough.

## `final`

| cell | airtime | bit/s | % of ergodic Shannon | against 8hs2 | against 8hs2-patient | read | work, 8hs2's |
|---|---|---|---|---|---|---|---|
| white noise -12 dB | 7.67 s | 134 | 57.7 | -13.4% ±1.2 (40/0) | -11.1% ±0.9 (37/0) | 40/40 | 3.5, 2.6 s |
| white noise -9 dB | 5.07 s | 202 | 49.8 | -1.5% ±0.7 (13/5) | -0.8% ±0.6 (11/6) | 40/40 | 2.4, 1.6 s |
| white noise -6 dB | 3.40 s | 301 | 45.4 | -0.5% ±0.3 (6/2) | +0.0% ±0.3 (4/4) | 40/40 | 2.0, 1.1 s |
| moderate -6 dB | 4.55 s | 225 | 40.1 | +1.5% ±1.2 (10/13) | +2.1% ±1.3 (9/15) | 40/40 | 3.3, 1.6 s |
| disturbed -12 dB | 10.58 s | 97 | 46.2 | -23.2% ±3.9 (37/1) | -12.6% ±1.5 (37/1) | 40/40 | 4.9, 4.1 s |

## `final45`

| cell | airtime | bit/s | % of ergodic Shannon | against 8hs2 | against 8hs2-patient | read | work, 8hs2's |
|---|---|---|---|---|---|---|---|
| white noise -12 dB | 7.67 s | 133 | 57.6 | -13.4% ±1.2 (38/0) | -11.0% ±1.0 (36/0) | 40/40 | 3.3, 2.6 s |
| moderate -6 dB | 4.46 s | 230 | 40.9 | -0.6% ±1.0 (11/7) | -0.0% ±1.0 (9/7) | 40/40 | 3.0, 1.6 s |

## `no_splice`

| cell | airtime | bit/s | % of ergodic Shannon | against 8hs2 | against 8hs2-patient | read | work, 8hs2's |
|---|---|---|---|---|---|---|---|
| moderate -6 dB | 4.47 s | 229 | 40.8 | -0.3% ±0.6 (9/4) | +0.2% ±0.6 (7/6) | 40/40 | 2.9, 1.6 s |

## `no_weak`

| cell | airtime | bit/s | % of ergodic Shannon | against 8hs2 | against 8hs2-patient | read | work, 8hs2's |
|---|---|---|---|---|---|---|---|
| moderate -6 dB | 4.59 s | 223 | 39.7 | +2.5% ±1.2 (4/15) | +3.0% ±1.3 (4/16) | 40/40 | 1.9, 1.6 s |

## `rule`

| cell | airtime | bit/s | % of ergodic Shannon | against 8hs2 | against 8hs2-patient | read | work, 8hs2's |
|---|---|---|---|---|---|---|---|
| moderate -6 dB | 4.47 s | 229 | 40.8 | -0.3% ±0.2 (2/0) | +0.2% ±0.2 (0/2) | 40/40 | 2.0, 1.6 s |

## `splice`

| cell | airtime | bit/s | % of ergodic Shannon | against 8hs2 | against 8hs2-patient | read | work, 8hs2's |
|---|---|---|---|---|---|---|---|
| moderate -6 dB | 4.57 s | 224 | 39.9 | +1.9% ±1.1 (4/16) | +2.4% ±1.1 (4/17) | 40/40 | 2.8, 1.6 s |
