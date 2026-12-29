#!/bin/sh
# a REAL two-part stream on the splice machinery: 8 phases filtered until 1.2 s, then 4 phases filtered. Fresh seeds, white noise
B="uv run --with numba --with numpy --with scipy python limit/bench.py --seed0 2000 --jobs 1 --out limit/dense/final.jsonl --modem dense.modems:s84_12"
$B --trials 40 --channel awgn --snr=0,6,3,-3,-6
$B --trials 24 --channel awgn --snr=-12
