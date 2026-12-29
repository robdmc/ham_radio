#!/bin/bash
# verdict cells for one modem on seeds 2000..: usage verdict.sh MODEM "channel snr trials [since]" ...
cd /Users/rob/rob/repos/ham_radio/fountain_idea
B="uv run --with numba --with numpy --with scipy python limit/bench.py"; NAME=$1; shift
for cell in "$@"; do set -- $cell; S=""; [ -n "$4" ] && S="--since $4"
  $B --modem $NAME --channel $1 --snr=$2 --trials $3 $S --seed0 2000 --jobs 1 --out limit/iterate/out/verdict.jsonl | grep -v "^    "; done
