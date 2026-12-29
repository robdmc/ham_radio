#!/bin/sh
# the reference for the final comparison: 8hs2-patient on seed0 2000, the cells baseline.jsonl does not hold
B="uv run --with numba --with numpy --with scipy python limit/bench.py --seed0 2000 --jobs 1 --out limit/dense/final.jsonl --modem 8hs2-patient"
$B --trials 40 --channel awgn --snr=0,-3,3,6,-6
$B --trials 40 --channel measured,moderate,disturbed --snr=0
$B --trials 40 --channel measured,moderate,disturbed --snr=6
