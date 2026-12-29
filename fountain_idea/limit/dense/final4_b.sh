#!/bin/sh
# 4 phases through the filter, fresh seeds (seed0 2000), dense throughout: fading
B="uv run --with numba --with numpy --with scipy python limit/bench.py --seed0 2000 --jobs 1 --out limit/dense/final.jsonl --modem dense.modems:g22p4"
$B --trials 40 --channel measured,moderate,disturbed --snr=0
$B --trials 40 --channel measured,moderate,disturbed --snr=-6
$B --trials 40 --channel measured,moderate,disturbed --snr=6
