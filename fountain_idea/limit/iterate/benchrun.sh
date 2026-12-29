#!/bin/bash
# shared benchmark for one receiver variant on white noise, seeds 2000.. (pairs with limit/bench_runs/baseline.jsonl); usage: benchrun.sh NAME TRIALS
cd /Users/rob/rob/repos/ham_radio/fountain_idea
B="uv run --with numba --with numpy --with scipy python limit/bench.py"
NAME=$1; TRIALS=$2
for cell in "-15 10.5" "-12 5.5" "-9 3.3" "-6 2.2" "0 1.3"; do set -- $cell; snr=$1; since=$2; name=$NAME; trials=$TRIALS
  $B --modem iterate.fixed:$name --channel awgn --snr=$snr --since $since --trials $trials --seed0 2000 --jobs 1 --out limit/iterate/out/bench.jsonl
done
