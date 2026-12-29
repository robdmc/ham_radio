#!/bin/bash
# shared benchmark for one receiver variant on fading paths, seeds 2000.. (pairs with limit/bench_runs/baseline.jsonl); usage: benchfade.sh NAME TRIALS
cd /Users/rob/rob/repos/ham_radio/fountain_idea
B="uv run --with numba --with numpy --with scipy python limit/bench.py"
NAME=$1; TRIALS=$2
for cell in "measured -12" "disturbed -12" "moderate -12" "measured -6" "disturbed -6"; do set -- $cell
  $B --modem iterate.fixed:$NAME --channel $1 --snr=$2 --trials $TRIALS --seed0 2000 --jobs 1 --out limit/iterate/out/bench.jsonl
done
