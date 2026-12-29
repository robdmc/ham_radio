cd /Users/rob/rob/repos/ham_radio/fountain_idea; export PYTHONPATH=limit/code; B="uv run --with numba --with numpy --with scipy python limit/bench.py --trials 40 --jobs 1 --seed0 2000 --out limit/code/out/bench.jsonl"
while kill -0 80551 2>/dev/null; do sleep 1; done
$B --modem codemodems:joined --channel awgn --snr=-15,-12
$B --modem codemodems:joined --channel disturbed --snr=-12
