#!/bin/sh
# 4 phases through the filter, fresh seeds (seed0 2000), dense throughout: white noise
B="uv run --with numba --with numpy --with scipy python limit/bench.py --seed0 2000 --jobs 1 --out limit/dense/final.jsonl --modem dense.modems:g22p4"
$B --trials 40 --channel awgn --snr=0,-3,-6,3,6
$B --trials 24 --channel awgn --snr=-12
$B --trials 24 --channel awgn --snr=-9
