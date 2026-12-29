#!/bin/sh
# the final comparison on fresh seeds (seed0 2000, not the tuning seeds): the dense shape as chosen (g22), dense throughout
B="uv run --with numba --with numpy --with scipy python limit/bench.py --seed0 2000 --jobs 1 --out limit/dense/final.jsonl --modem dense.modems:g22"
$B --trials 40 --channel awgn --snr=0,-3,3,6,-6
$B --trials 40 --channel measured,moderate,disturbed --snr=0
$B --trials 40 --channel measured,moderate,disturbed --snr=6
$B --trials 40 --channel measured,moderate,disturbed --snr=-6
$B --trials 24 --channel awgn --snr=-12
