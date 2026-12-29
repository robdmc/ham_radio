#!/bin/sh
# bash limit/dense/g3.sh "MODEM TRIALS CHANNELS SNRS" ... : cells of the 16-cell grid on the reporting seeds (seed0 2000), into limit/dense/grid3.jsonl
cd "$(dirname "$0")/../.."
for job in "$@"; do set -- $job; uv run --with numba --with numpy --with scipy python limit/bench.py --modem $1 --trials $2 --channel $3 --snr=$4 --jobs 1 --seed0 2000 --out limit/dense/grid3.jsonl | cut -c1-130 | grep read; done
