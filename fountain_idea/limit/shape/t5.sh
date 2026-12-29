#!/bin/sh
# bash limit/shape/t5.sh "MODEM TRIALS CHANNELS SNRS SEED0" ... -> limit/shape/runs.jsonl
cd "$(dirname "$0")/../.."
for job in "$@"; do set -- $job; uv run --with numba --with numpy --with scipy python limit/bench.py --modem $1 --trials $2 --channel $3 --snr=$4 --jobs 1 --seed0 $5 --out limit/shape/runs.jsonl | cut -c1-130 | grep read; done
