#!/bin/bash
# round 3 verdict cells on the integrator's final of 01:52, seeds 2000.. (pairs with limit/final/out/grid.jsonl, modem final.modem:final): usage verdict3.sh MODEM "channel snr trials" ...
cd /Users/rob/rob/repos/ham_radio/fountain_idea
B="uv run --with numba --with numpy --with scipy python limit/bench.py"; NAME=$1; shift
for cell in "$@"; do set -- $cell; $B --modem $NAME --channel $1 --snr=$2 --trials $3 --seed0 2000 --jobs 1 --out limit/iterate/out/v4.jsonl | grep -v "^    "; done
