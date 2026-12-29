cd /Users/rob/rob/repos/ham_radio/fountain_idea; export PYTHONPATH=limit/code; B="uv run --with numba --with numpy --with scipy python limit/bench.py --trials 40 --jobs 1 --seed0 $1 --out limit/code/out/bench.jsonl"
$B --modem codemodems:ladder --channel awgn --snr=-15,-12
$B --modem codemodems:eager --channel awgn --snr=-15,-12
$B --modem codemodems:ladder --channel measured,quiet,moderate,disturbed --snr=-12
$B --modem codemodems:ladder,codemodems:eager --channel awgn --snr=-6,0
$B --modem codemodems:eager --channel measured,moderate --snr=-12
