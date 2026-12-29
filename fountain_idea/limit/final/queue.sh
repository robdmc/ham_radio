# bash limit/final/queue.sh "MODEM CHANNELS SNRS SEED0 FILE" ... : 40 trials a cell (or a sixth word), one core, into limit/final/out/FILE
cd "$(dirname "$0")/../.."
for job in "$@"; do set -- $job; uv run --with numba --with numpy --with scipy python limit/bench.py --modem $1 --channel $2 --snr=$3 --trials ${6:-40} --jobs 1 --seed0 $4 --out limit/final/out/$5; done
