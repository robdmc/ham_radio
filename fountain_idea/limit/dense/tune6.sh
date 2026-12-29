#!/bin/sh
# what a dense second costs a weak listener, by whether the receiver knows the filter (tuning seeds, white noise, -12 dB)
B="uv run --with numba --with numpy --with scipy python limit/bench.py --trials 12 --seed0 1000 --jobs 1 --out limit/dense/tune.jsonl --channel awgn --snr=-12"
for m in dense.modems:k22 8hs2-patient dense.modems:g22; do $B --modem $m; done
