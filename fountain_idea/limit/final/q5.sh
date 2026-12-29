cd "$(dirname "$0")/../.."
while pgrep -f "[r]un.sh four35 $1" >/dev/null; do sleep 1; done; shift
for job in "$@"; do set -- $job; uv run --with numba --with numpy --with scipy python limit/bench.py --modem $1 --channel $2 --snr=$3 --trials 40 --jobs 1 --seed0 $4 --out limit/final/out/$5; done
