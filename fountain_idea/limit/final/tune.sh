# bash limit/final/tune.sh "FACTORY CHANNELS SNRS" ... : 16 trials a cell on the tuning seeds, into limit/final/out/tune.jsonl
cd "$(dirname "$0")/../.."
for job in "$@"; do set -- $job; uv run --with numba --with numpy --with scipy python limit/bench.py --modem final.modem:$1 --channel $2 --snr=$3 --trials 16 --jobs 1 --seed0 1000 --out limit/final/out/tune.jsonl | cut -c1-110 | grep read; done
