#!/bin/sh
# third look on the tuning seeds: the receiver that knows the filter (cpmf.py)
B="uv run --with numba --with numpy --with scipy python limit/bench.py --trials 12 --seed0 1000 --jobs 1 --out limit/dense/tune.jsonl"
$B --modem dense.modems:k22 --channel awgn --snr=0,6,-6
$B --modem dense.modems:k22 --channel measured,disturbed --snr=0
$B --modem dense.modems:k22 --channel measured,disturbed --snr=6,-6
