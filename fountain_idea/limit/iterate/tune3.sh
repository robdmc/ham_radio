#!/bin/bash
# round 3 tuning runs on seeds 1000.. (never the verdict seeds): usage tune3.sh TRIALS "channel snr since" NAME [NAME ...]   (NAME: a factory in limit/iterate/path.py)
cd /Users/rob/rob/repos/ham_radio/fountain_idea
B="uv run --with numba --with numpy --with scipy python limit/bench.py"; T=$1; set -- $2 "${@:3}"; C=$1; S=$2; SINCE=$3; shift 3
for NAME in "$@"; do $B --modem iterate.path:$NAME --channel $C --snr=$S --since $SINCE --trials $T --seed0 1000 --jobs 1 --out limit/iterate/out/tune3.jsonl | grep -v "^    "; done
