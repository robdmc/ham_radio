#!/bin/sh
# the gentler filter (24 samples a symbol, ripple 0.6 dB) in white noise, tuning seeds
B="uv run --with numba --with numpy --with scipy python limit/bench.py --trials 12 --seed0 1000 --jobs 1 --out limit/dense/tune.jsonl --channel awgn --snr=0,6,-6"
$B --modem dense.modems:g24
$B --modem dense.modems:k24
