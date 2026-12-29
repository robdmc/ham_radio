#!/bin/sh
# fading at 0 dB on the tuning seeds, 24 trials: does a wider search, a known filter or a gentler filter help where echoes are?
B="uv run --with numba --with numpy --with scipy python limit/bench.py --trials 24 --seed0 1000 --jobs 1 --out limit/dense/tune.jsonl --channel measured,disturbed --snr=0"
for m in 8hs2-patient dense.modems:g22 dense.modems:g24 dense.modems:k24 dense.modems:k22 dense.modems:k22w; do $B --modem $m; done
