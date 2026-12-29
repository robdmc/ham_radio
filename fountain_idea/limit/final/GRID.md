# What the combined modem is worth

Written by `limit/final/grid.py`, 2026-12-29 00:57. `limit/bench.py`, 40 trials a cell, seeds 2000-2039, 128 bytes, no padding. Bit/s counts the 1024 message bits over all airtime.
Change in airtime, ± standard error, trial by trial against today's modem as built (`8hs2`) and with its give-up rule off (`8hs2-patient`); in brackets trials shorter / longer. Work: seconds of processor time a trial on a shared machine, from the Shannon airtime on; rough.

## `final`

| cell | airtime | bit/s | % of ergodic Shannon | against 8hs2 | against 8hs2-patient | read | work, 8hs2's |
|---|---|---|---|---|---|---|---|
| white noise -15 dB | 13.53 s | 76 | 60.4 | -23.3% ±3.7 (38/0) | -14.8% ±0.9 (38/0) | 40/40 | 6.5, 4.2 s |
| white noise -12 dB | 7.67 s | 133 | 57.6 | -13.4% ±1.2 (38/0) | -11.0% ±1.0 (36/0) | 40/40 | 3.3, 2.6 s |
| white noise -9 dB | 5.06 s | 202 | 49.8 | -1.5% ±0.7 (16/5) | -0.9% ±0.6 (13/6) | 40/40 | 3.5, 1.6 s |
| white noise -6 dB | 3.34 s | 306 | 46.2 | -2.2% ±0.4 (18/0) | -1.7% ±0.4 (14/0) | 40/40 | 2.6, 1.1 s |
| white noise -3 dB | 2.57 s | 399 | 39.9 | -1.3% ±0.4 (11/0) | -0.7% ±0.3 (6/0) | 40/40 | 2.2, 0.8 s |
| white noise 0 dB | 2.12 s | 484 | 34.5 | -0.5% ±0.3 (3/0) | -0.5% ±0.3 (3/0) | 40/40 | 1.7, 0.6 s |
| measured -12 dB | 10.19 s | 100 | 46.4 | -15.8% ±3.1 (40/0) | -14.5% ±3.1 (39/0) | 40/40 | 5.5, 5.7 s |
| measured -6 dB | 4.35 s | 235 | 39.7 | -2.4% ±1.0 (17/4) | -1.5% ±1.0 (12/5) | 40/40 | 2.7, 2.6 s |
| measured 0 dB | 2.62 s | 390 | 31.4 | -0.8% ±0.5 (7/1) | -0.3% ±0.5 (5/2) | 40/40 | 2.0, 1.3 s |
| moderate -12 dB | 10.07 s | 102 | 48.5 | -12.4% ±3.2 (35/2) | -9.5% ±1.6 (31/2) | 40/40 | 4.9, 4.1 s |
| moderate -6 dB | 4.46 s | 230 | 40.9 | -0.6% ±1.0 (11/7) | -0.0% ±1.0 (9/7) | 40/40 | 3.0, 1.6 s |
| moderate 0 dB | 2.51 s | 408 | 34.8 | -0.7% ±0.3 (5/0) | -0.4% ±0.2 (3/0) | 40/40 | 2.1, 0.7 s |
| disturbed -12 dB | 10.69 s | 96 | 45.7 | -22.4% ±4.2 (35/0) | -11.7% ±1.4 (35/0) | 40/40 | 5.3, 4.1 s |
| disturbed -6 dB | 4.59 s | 223 | 39.7 | -2.6% ±0.8 (20/3) | -1.7% ±0.7 (14/3) | 40/40 | 3.4, 1.9 s |
| disturbed 0 dB | 2.49 s | 411 | 35.1 | -1.6% ±0.6 (10/0) | -1.0% ±0.4 (6/0) | 40/40 | 1.8, 0.8 s |
| quiet -12 dB | 10.57 s | 97 | 46.3 | -20.6% ±6.8 (32/1) | -9.9% ±2.5 (32/3) | 40/40 | 4.0, 4.3 s |
| quiet -6 dB | 4.88 s | 210 | 37.4 | -3.1% ±0.9 (18/1) | -2.2% ±0.8 (12/1) | 40/40 | 2.6, 2.0 s |
| quiet 0 dB | 2.68 s | 381 | 32.6 | +0.4% ±0.5 (1/1) | +0.4% ±0.5 (1/1) | 40/40 | 1.7, 0.9 s |

## `final35`

| cell | airtime | bit/s | % of ergodic Shannon | against 8hs2 | against 8hs2-patient | read | work, 8hs2's |
|---|---|---|---|---|---|---|---|
| white noise -12 dB | 7.67 s | 134 | 57.7 | -13.4% ±1.2 (40/0) | -11.1% ±0.9 (37/0) | 40/40 | 3.5, 2.6 s |
| white noise -9 dB | 5.07 s | 202 | 49.8 | -1.5% ±0.7 (13/5) | -0.8% ±0.6 (11/6) | 40/40 | 2.4, 1.6 s |
| white noise -6 dB | 3.40 s | 301 | 45.4 | -0.5% ±0.3 (6/2) | +0.0% ±0.3 (4/4) | 40/40 | 2.0, 1.1 s |
| measured -12 dB | 10.06 s | 102 | 47.0 | -16.8% ±3.0 (39/0) | -15.5% ±3.0 (38/0) | 40/40 | 5.0, 5.7 s |
| moderate -12 dB | 9.84 s | 104 | 49.6 | -14.4% ±3.1 (37/1) | -11.5% ±1.6 (36/2) | 40/40 | 4.6, 4.1 s |
| moderate -6 dB | 4.55 s | 225 | 40.1 | +1.5% ±1.2 (10/13) | +2.1% ±1.3 (9/15) | 40/40 | 3.3, 1.6 s |
| disturbed -12 dB | 10.58 s | 97 | 46.2 | -23.2% ±3.9 (37/1) | -12.6% ±1.5 (37/1) | 40/40 | 4.9, 4.1 s |
| quiet -12 dB | 10.43 s | 98 | 46.8 | -21.6% ±7.2 (34/2) | -11.0% ±2.8 (33/3) | 40/40 | 4.5, 4.3 s |

## `no_splice`

| cell | airtime | bit/s | % of ergodic Shannon | against 8hs2 | against 8hs2-patient | read | work, 8hs2's |
|---|---|---|---|---|---|---|---|
| moderate -6 dB | 4.47 s | 229 | 40.8 | -0.3% ±0.6 (9/4) | +0.2% ±0.6 (7/6) | 40/40 | 2.9, 1.6 s |

## `no_weak`

| cell | airtime | bit/s | % of ergodic Shannon | against 8hs2 | against 8hs2-patient | read | work, 8hs2's |
|---|---|---|---|---|---|---|---|
| white noise -12 dB | 7.85 s | 130 | 56.3 | -11.3% ±1.2 (36/0) | -8.9% ±0.9 (34/0) | 40/40 | 5.1, 2.6 s |

## `rule`

| cell | airtime | bit/s | % of ergodic Shannon | against 8hs2 | against 8hs2-patient | read | work, 8hs2's |
|---|---|---|---|---|---|---|---|
| moderate -6 dB | 4.47 s | 229 | 40.8 | -0.3% ±0.2 (2/0) | +0.2% ±0.2 (0/2) | 40/40 | 2.0, 1.6 s |
