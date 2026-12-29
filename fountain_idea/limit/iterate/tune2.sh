#!/bin/bash
# tuning runs on seeds 1000.. (never the verdict seeds): usage tune2.sh MODEM "channel snr" ...
cd /Users/rob/rob/repos/ham_radio/fountain_idea
B="uv run --with numba --with numpy --with scipy python limit/bench.py"; NAME=$1; shift
for cell in "$@"; do set -- $cell; $B --modem $NAME --channel $1 --snr=$2 --trials 12 --seed0 1000 --jobs 1 --out limit/iterate/out/tune.jsonl | grep -v "^    "; done
