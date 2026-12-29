#!/bin/sh
# bash limit/dense/t3.sh "FACTORY CHANNELS SNRS" ... : 16 trials a cell on the tuning seeds (seed0 1000, the integrator's), into limit/dense/tune3.jsonl
cd "$(dirname "$0")/../.."
for job in "$@"; do set -- $job; uv run --with numba --with numpy --with scipy python limit/bench.py --modem dense.stream3:$1 --channel $2 --snr=$3 --trials 16 --jobs 1 --seed0 1000 --out limit/dense/tune3.jsonl | cut -c1-120 | grep read; done
