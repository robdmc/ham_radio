#!/bin/bash
# round 3 verdict cells, seeds 2000.. (pairs with limit/final/out/grid.jsonl): usage verdict3.sh MODEM "channel snr trials" ...
cd /Users/rob/rob/repos/ham_radio/fountain_idea
B="uv run --with numba --with numpy --with scipy python limit/bench.py"; NAME=$1; shift
for cell in "$@"; do set -- $cell; $B --modem $NAME --channel $1 --snr=$2 --trials $3 --seed0 2000 --jobs 1 --out limit/iterate/out/v3.jsonl | grep -v "^    "; done
