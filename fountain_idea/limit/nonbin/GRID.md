# The 64-valued code in the combined modem: the rule's table

`nb` = `nb_const` = `limit/nonbin/modem.py:Modem(code="nb", ...)`, today's 8 phases throughout (constant power), its own give-up rule and skipping, a try every 5%.
`limit/bench.py`, seeds 2000-2039, 40 trials a cell (white -15 dB: 24), paired trial by trial with `limit/bench_runs/baseline.jsonl` and `limit/final/out/grid.jsonl`.
`turbo40`: the turbo code, 8 phases throughout, all receiver switches, 40 passes in the weak-signal loop (the fairness bar; 24 trials). Written by `limit/nonbin/table.py 2000 limit/nonbin/out/grid.jsonl nb_const turbo40`. Work: processor seconds a trial on a machine loaded 3 times over; rough.

Percent gain in bit/s over `8hs2-patient`, ± paired standard error [trials paired], seeds from 2000

| modem | mean | worst | white -12 | measured -12 | moderate -12 | disturbed -12 | white -6 | measured -6 | moderate -6 | disturbed -6 | white +0 | measured +0 | moderate +0 | disturbed +0 | white +6 | measured +6 | moderate +6 | disturbed +6 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `nb_const` | +5.0 ±0.4 (16 cells) | -1.7 | +13.2 ±1.5 [40] | +18.7 ±2.8 [40] | +15.8 ±1.9 [40] | +19.1 ±1.8 [40] | +1.0 ±0.9 [40] | +2.6 ±1.4 [40] | +4.7 ±2.0 [40] | +6.5 ±1.7 [40] | -1.1 ±0.7 [40] | +0.7 ±1.2 [40] | -0.1 ±1.0 [40] | -0.9 ±0.7 [40] | -0.1 ±0.6 [40] | +1.0 ±0.9 [40] | -1.7 ±0.5 [40] | +1.1 ±0.8 [40] |
| `turbo40` | +5.3 ±0.9 (1 cells) | +5.3 | +5.3 ±0.9 [24] |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| `final` | +4.3 ±0.4 (16 cells) | -2.9 | +3.6 ±1.1 [40] | +10.4 ±3.4 [40] | +4.5 ±1.8 [40] | +8.2 ±1.3 [40] | +0.0 ±0.8 [40] | +0.4 ±1.3 [40] | -2.9 ±1.2 [40] | -0.2 ±1.9 [40] | +8.1 ±0.9 [40] | +7.6 ±2.2 [40] | +4.2 ±0.9 [40] | +3.7 ±1.3 [40] | +3.1 ±0.7 [40] | +9.7 ±3.1 [40] | +3.3 ±1.1 [40] | +4.4 ±1.1 [40] |
| `final_weak` | +3.8 ±0.3 (16 cells) | -0.0 | +12.4 ±1.1 [40] | +16.9 ±3.0 [40] | +10.5 ±1.8 [40] | +13.2 ±1.6 [40] | +1.7 ±0.4 [40] | +1.6 ±1.0 [40] | +0.0 ±1.0 [40] | +1.7 ±0.8 [40] | +0.5 ±0.3 [40] | +0.3 ±0.5 [40] | +0.4 ±0.2 [40] | +1.0 ±0.4 [40] | +0.1 ±0.1 [40] | -0.0 ±0.0 [40] | +0.7 ±0.3 [40] | +0.5 ±0.3 [40] |

| cell | modem | airtime | bit/s | read | work a trial | against 8hs2-patient (airtime) |
|---|---|---|---|---|---|---|
| white -15 | `nb_const` | 13.47 s ±0.20 | 76 | 24/24 | 13.8 s | -15.6% |
| white -15 | `turbo40` | 14.78 s ±0.17 | 69 | 24/24 | 11.9 s | -7.4% |
| white -15 | `final` | 14.38 s ±0.11 | 71 | 40/40 | 8.0 s | -9.5% |
| white -15 | `final_weak` | 13.53 s ±0.10 | 76 | 40/40 | 6.5 s | -14.8% |
| white -15 | `8hs2-patient` | 15.89 s ±0.16 | 64 | 40/40 | 7.0 s |  |
| white -9 | `nb_const` | 4.82 s ±0.03 | 212 | 40/40 | 7.6 s | -5.7% |
| white -9 | `final` | 5.39 s ±0.05 | 190 | 40/40 | 4.2 s | +5.5% |
| white -9 | `final_weak` | 5.06 s ±0.04 | 202 | 40/40 | 3.5 s | -0.9% |
| white -9 | `8hs2-patient` | 5.11 s ±0.03 | 200 | 40/40 | 3.0 s |  |
| white -12 | `nb_const` | 7.62 s ±0.06 | 134 | 40/40 | 8.1 s | -11.7% |
| white -12 | `turbo40` | 8.21 s ±0.09 | 125 | 24/24 | 6.4 s | -5.0% |
| white -12 | `final` | 8.32 s ±0.07 | 123 | 40/40 | 3.3 s | -3.5% |
| white -12 | `final_weak` | 7.67 s ±0.06 | 133 | 40/40 | 3.3 s | -11.0% |
| white -12 | `8hs2-patient` | 8.62 s ±0.09 | 119 | 40/40 | 4.5 s |  |
| measured -12 | `nb_const` | 10.03 s ±0.62 | 102 | 40/40 | 11.3 s | -15.8% |
| measured -12 | `final` | 10.79 s ±0.51 | 95 | 40/40 | 5.6 s | -9.4% |
| measured -12 | `final_weak` | 10.19 s ±0.54 | 100 | 40/40 | 5.5 s | -14.5% |
| measured -12 | `8hs2-patient` | 11.91 s ±0.86 | 86 | 39/40 | 8.1 s |  |
| moderate -12 | `nb_const` | 9.61 s ±0.29 | 107 | 40/40 | 8.8 s | -13.6% |
| moderate -12 | `final` | 10.64 s ±0.30 | 96 | 40/40 | 5.2 s | -4.3% |
| moderate -12 | `final_weak` | 10.07 s ±0.29 | 102 | 40/40 | 4.9 s | -9.5% |
| moderate -12 | `8hs2-patient` | 11.13 s ±0.36 | 92 | 40/40 | 5.9 s |  |
| disturbed -12 | `nb_const` | 10.16 s ±0.27 | 101 | 40/40 | 9.4 s | -16.0% |
| disturbed -12 | `final` | 11.18 s ±0.28 | 92 | 40/40 | 6.0 s | -7.6% |
| disturbed -12 | `final_weak` | 10.69 s ±0.26 | 96 | 40/40 | 5.3 s | -11.7% |
| disturbed -12 | `8hs2-patient` | 12.10 s ±0.32 | 85 | 40/40 | 7.5 s |  |
| white -6 | `nb_const` | 3.37 s ±0.02 | 304 | 40/40 | 8.6 s | -1.0% |
| white -6 | `final` | 3.40 s ±0.02 | 301 | 40/40 | 2.2 s | -0.0% |
| white -6 | `final_weak` | 3.34 s ±0.02 | 306 | 40/40 | 2.6 s | -1.7% |
| white -6 | `8hs2-patient` | 3.40 s ±0.02 | 301 | 40/40 | 1.9 s |  |
| measured -6 | `nb_const` | 4.31 s ±0.21 | 238 | 40/40 | 9.4 s | -2.6% |
| measured -6 | `final` | 4.40 s ±0.24 | 233 | 40/40 | 2.9 s | -0.4% |
| measured -6 | `final_weak` | 4.35 s ±0.22 | 235 | 40/40 | 2.7 s | -1.5% |
| measured -6 | `8hs2-patient` | 4.42 s ±0.24 | 232 | 40/40 | 3.4 s |  |
| moderate -6 | `nb_const` | 4.26 s ±0.14 | 241 | 40/40 | 7.7 s | -4.5% |
| moderate -6 | `final` | 4.59 s ±0.19 | 223 | 40/40 | 2.6 s | +2.9% |
| moderate -6 | `final_weak` | 4.46 s ±0.17 | 230 | 40/40 | 3.0 s | -0.0% |
| moderate -6 | `8hs2-patient` | 4.46 s ±0.17 | 230 | 40/40 | 2.3 s |  |
| disturbed -6 | `nb_const` | 4.38 s ±0.10 | 234 | 40/40 | 7.2 s | -6.1% |
| disturbed -6 | `final` | 4.68 s ±0.15 | 219 | 40/40 | 3.0 s | +0.2% |
| disturbed -6 | `final_weak` | 4.59 s ±0.13 | 223 | 40/40 | 3.4 s | -1.7% |
| disturbed -6 | `8hs2-patient` | 4.67 s ±0.13 | 219 | 40/40 | 3.4 s |  |
| white +0 | `nb_const` | 2.15 s ±0.01 | 476 | 40/40 | 5.9 s | +1.1% |
| white +0 | `final` | 1.97 s ±0.01 | 520 | 40/40 | 1.6 s | -7.5% |
| white +0 | `final_weak` | 2.12 s ±0.01 | 484 | 40/40 | 1.7 s | -0.5% |
| white +0 | `8hs2-patient` | 2.13 s ±0.01 | 481 | 40/40 | 1.0 s |  |
| measured +0 | `nb_const` | 2.61 s ±0.12 | 392 | 40/40 | 6.1 s | -0.7% |
| measured +0 | `final` | 2.45 s ±0.12 | 419 | 40/40 | 1.8 s | -7.1% |
| measured +0 | `final_weak` | 2.62 s ±0.14 | 390 | 40/40 | 2.0 s | -0.3% |
| measured +0 | `8hs2-patient` | 2.63 s ±0.14 | 389 | 40/40 | 1.4 s |  |
| moderate +0 | `nb_const` | 2.52 s ±0.07 | 406 | 40/40 | 4.5 s | +0.1% |
| moderate +0 | `final` | 2.42 s ±0.08 | 423 | 40/40 | 1.5 s | -4.0% |
| moderate +0 | `final_weak` | 2.51 s ±0.08 | 408 | 40/40 | 2.1 s | -0.4% |
| moderate +0 | `8hs2-patient` | 2.52 s ±0.08 | 406 | 40/40 | 1.2 s |  |
| disturbed +0 | `nb_const` | 2.54 s ±0.05 | 403 | 40/40 | 4.6 s | +0.9% |
| disturbed +0 | `final` | 2.43 s ±0.06 | 422 | 40/40 | 1.4 s | -3.5% |
| disturbed +0 | `final_weak` | 2.49 s ±0.05 | 411 | 40/40 | 1.8 s | -1.0% |
| disturbed +0 | `8hs2-patient` | 2.52 s ±0.05 | 407 | 40/40 | 1.5 s |  |
| white +6 | `nb_const` | 1.64 s ±0.01 | 625 | 40/40 | 0.5 s | +0.1% |
| white +6 | `final` | 1.59 s ±0.01 | 645 | 40/40 | 1.0 s | -3.0% |
| white +6 | `final_weak` | 1.64 s ±0.01 | 626 | 40/40 | 0.2 s | -0.1% |
| white +6 | `8hs2-patient` | 1.64 s ±0.01 | 625 | 40/40 | 0.1 s |  |
| measured +6 | `nb_const` | 2.01 s ±0.09 | 510 | 40/40 | 2.5 s | -1.0% |
| measured +6 | `final` | 1.85 s ±0.07 | 554 | 40/40 | 1.1 s | -8.9% |
| measured +6 | `final_weak` | 2.03 s ±0.10 | 505 | 40/40 | 0.7 s | +0.0% |
| measured +6 | `8hs2-patient` | 2.03 s ±0.10 | 505 | 40/40 | 0.5 s |  |
| moderate +6 | `nb_const` | 1.87 s ±0.04 | 546 | 40/40 | 1.9 s | +1.7% |
| moderate +6 | `final` | 1.78 s ±0.04 | 574 | 40/40 | 1.1 s | -3.2% |
| moderate +6 | `final_weak` | 1.83 s ±0.03 | 559 | 40/40 | 0.6 s | -0.7% |
| moderate +6 | `8hs2-patient` | 1.84 s ±0.03 | 556 | 40/40 | 0.4 s |  |
| disturbed +6 | `nb_const` | 1.84 s ±0.03 | 556 | 40/40 | 2.1 s | -1.0% |
| disturbed +6 | `final` | 1.78 s ±0.02 | 575 | 40/40 | 1.1 s | -4.2% |
| disturbed +6 | `final_weak` | 1.85 s ±0.03 | 553 | 40/40 | 0.6 s | -0.5% |
| disturbed +6 | `8hs2-patient` | 1.86 s ±0.03 | 551 | 40/40 | 0.4 s |  |
