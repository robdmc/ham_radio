cd /Users/rob/rob/repos/ham_radio/fountain_idea; export PYTHONPATH=limit/code; B="uv run --with numba --with numpy --with scipy python limit/bench.py --trials 40 --jobs 1 --seed0 2000 --out limit/code/out/bench.jsonl"
while pgrep -f "codemodems:eager" >/dev/null; do sleep 1; done; pkill -f q3.sh; sleep 1; pkill -f "codemodems:ladder"
$B --modem codemodems:nimble --channel awgn --snr=-15,-12
$B --modem codemodems:nimble --channel quiet,moderate,disturbed,measured --snr=-12
$B --modem codemodems:nimble --channel awgn --snr=-9,-6,-3,0
$B --modem codemodems:quick --channel awgn --snr=-15,-12
$B --modem codemodems:nimble --channel moderate,measured,quiet,disturbed --snr=-6
$B --modem codemodems:quick --channel moderate,measured --snr=-12
