#!/bin/bash
# round 6 tuning runs on seeds 1000.. (never the verdict seeds), 16 signals a cell: usage tune6.sh "channel snr since" MODEM [MODEM ...]   (MODEM as bench takes it)
cd /Users/rob/rob/repos/ham_radio/fountain_idea
B="uv run --with numba --with numpy --with scipy python limit/bench.py"; set -- $1 "${@:2}"; C=$1; S=$2; SINCE=$3; shift 3
for NAME in "$@"; do $B --modem $NAME --channel $C --snr=$S --since $SINCE --trials 16 --seed0 1000 --jobs 1 --out limit/iterate/out/tune6.jsonl | grep -v "^    "; done
