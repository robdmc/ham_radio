# What the combined modem is worth

Written by `limit/final/grid.py`, 2026-12-29 03:57. `limit/bench.py`, 128 bytes, no padding, peak power 1, SNR in 3 kHz. Bit/s counts the 1024 message bits over all airtime.
Every comparison is paired trial by trial (same message, path and noise). `8hs2` is the modem as built, `8hs2-patient` the same with its give-up rule off. ± is one standard error; in brackets, trials shorter / longer.
Wrong: wrong messages plus claimed airtimes that failed when decoded again. Work: processor seconds a trial from the Shannon airtime on, on a shared machine, so rough.

# The grid the choices were made on (seeds 2000-2039)

Not fresh: plans, code and known symbols were picked on these. The 64-valued code as nonbin ran it, and the variations of its known symbols (`final_thin`: runs every 60, not adopted because blind finding suffers):

| modem | mean | worst | white -12 | measured -12 | moderate -12 | disturbed -12 | white -6 | measured -6 | moderate -6 | disturbed -6 | white +0 | measured +0 | moderate +0 | disturbed +0 | white +6 | measured +6 | moderate +6 | disturbed +6 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `opening of 20, nonbin's bars` | +5.0 ±0.4 (16 cells) | -1.7 | +13.2 ±1.5 | +18.7 ±2.8 | +15.8 ±1.9 | +19.1 ±1.8 | +1.0 ±0.9 | +2.6 ±1.4 | +4.7 ±2.0 | +6.5 ±1.7 | -1.1 ±0.7 | +0.7 ±1.2 | -0.1 ±1.0 | -0.9 ±0.7 | -0.1 ±0.6 | +1.0 ±0.9 | -1.7 ±0.5 | +1.1 ±0.8 |
| `opening of 10` | +1.7 ±0.4 (7 cells) | +0.2 |  |  |  |  |  |  |  |  | +0.2 ±0.6 | +1.8 ±1.5 | +1.4 ±1.1 | +0.7 ±0.9 | +1.5 ±0.4 | +3.9 ±1.7 |  | +2.1 ±0.9 |
| `final_thin` | +9.7 ±0.5 (14 cells) | +1.0 | +19.4 ±2.1 | +23.0 ±3.1 | +24.5 ±3.0 | +24.2 ±2.8 | +4.6 ±0.9 | +6.2 ±1.4 | +7.3 ±2.0 | +8.1 ±1.7 | +3.3 ±0.6 |  | +4.1 ±1.0 | +1.0 ±1.2 | +4.6 ±0.5 |  | +2.7 ±0.7 | +2.9 ±1.1 |
| `final_turbo` | +3.8 ±0.3 (16 cells) | -0.0 | +12.4 ±1.1 | +16.9 ±3.0 | +10.5 ±1.8 | +13.2 ±1.6 | +1.7 ±0.4 | +1.6 ±1.0 | +0.0 ±1.0 | +1.7 ±0.8 | +0.5 ±0.3 | +0.3 ±0.5 | +0.4 ±0.2 | +1.0 ±0.4 | +0.1 ±0.1 | -0.0 ±0.0 | +0.7 ±0.3 | +0.5 ±0.3 |
| `final_open` | +4.3 ±0.4 (16 cells) | -2.9 | +3.6 ±1.1 | +10.4 ±3.4 | +4.5 ±1.8 | +8.2 ±1.3 | +0.0 ±0.8 | +0.4 ±1.3 | -2.9 ±1.2 | -0.2 ±1.9 | +8.1 ±0.9 | +7.6 ±2.2 | +4.2 ±0.9 | +3.7 ±1.3 | +3.1 ±0.7 | +9.7 ±3.1 | +3.3 ±1.1 | +4.4 ±1.1 |

Taking one change out of `final_turbo`:

- `no_weak`, white -12 dB: -8.9% ±0.9 (34/0) against patient, `final_turbo` -11.0% ±1.0 (36/0)
- `no_splice`, white -12 dB: -5.3% ±0.6 (31/0) against patient, `final_turbo` -11.0% ±1.0 (36/0)
- `no_splice`, moderate -6 dB: +0.2% ±0.6 (7/6) against patient, `final_turbo` -0.0% ±1.0 (9/7)
- `no_parity`, white -15 dB: -12.7% ±1.2 (36/1) against patient, `final_turbo` -14.8% ±0.9 (38/0)
