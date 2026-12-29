cd /Users/rob/rob/repos/ham_radio/fountain_idea; export PYTHONPATH=limit/code; B="uv run --with numba --with numpy --with scipy python limit/bench.py --trials 40 --jobs 1 --seed0 2000 --out limit/code/out/bench.jsonl"
until [ -e limit/code/out/bench.jsonl ] && grep -q '"nimble\|codemodems:quick' limit/code/out/none 2>/dev/null || pgrep -f "bench.py.*codemodems:quick" >/dev/null; do sleep 1; done; pkill -f "bash q5.sh"; sleep 1; pkill -f "codemodems:quick"
$B --modem codemodems:joined,codemodems:joined5 --channel awgn --snr=-15
$B --modem codemodems:joined --channel awgn --snr=-12
$B --modem codemodems:joined --channel disturbed --snr=-12
