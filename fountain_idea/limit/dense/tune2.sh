#!/bin/sh
# second look on the tuning seeds: the legal cut-off, and fading at 0 dB
B="uv run --with numba --with numpy --with scipy python limit/bench.py --trials 12 --seed0 1000 --jobs 1 --out limit/dense/tune.jsonl"
$B --modem dense.modems:g22 --channel awgn --snr=-6,0,6
$B --modem dense.modems:g22 --channel measured,disturbed --snr=0
$B --modem 8hs2-patient --channel measured,disturbed --snr=0
$B --modem dense.modems:r25 --channel awgn --snr=-6,0,6
$B --modem dense.modems:g22 --channel measured,disturbed --snr=6,-6
$B --modem 8hs2-patient --channel measured,disturbed --snr=6,-6
