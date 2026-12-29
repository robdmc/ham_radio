# bash limit/final/run.sh "FACTORY CHANNELS SNRS" ... : 40 benchmark trials a cell, one core, one after another, into limit/final/out/grid.jsonl
cd "$(dirname "$0")/../.."
for job in "$@"; do set -- $job; uv run --with numba --with numpy --with scipy python limit/bench.py --modem $( [ "${1#8hs2}" = "$1" ] && echo final.modem:)$1 --channel $2 --snr=$3 --trials 40 --jobs 1 --seed0 2000 --out limit/final/out/grid.jsonl; done
