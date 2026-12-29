#!/bin/sh
# the weak-listener cells of the final comparison (run on the second core once the reference is done)
B="uv run --with numba --with numpy --with scipy python limit/bench.py --seed0 2000 --jobs 1 --out limit/dense/final.jsonl --modem dense.modems:g22"
$B --trials 24 --channel awgn --snr=-12
$B --trials 24 --channel measured,moderate,disturbed --snr=-6
