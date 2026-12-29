#!/bin/sh
# 4 phases through the filter (tuning seeds): a middle-strength shape, not a strong-listener one
B="uv run --with numba --with numpy --with scipy python limit/bench.py --seed0 1000 --jobs 1 --out limit/dense/tune.jsonl --modem dense.modems:g22p4"
$B --trials 12 --channel awgn --snr=-6,0,6
$B --trials 24 --channel measured,disturbed --snr=0
