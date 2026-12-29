cd /Users/rob/rob/repos/ham_radio/fountain_idea; export PYTHONPATH=limit/code; B="uv run --with numba --with numpy --with scipy python limit/bench.py --trials 40 --jobs 1 --seed0 2000 --out limit/code/out/bench.jsonl"
until grep -q "nimble awgn 0 dB" limit/code/out/q5.log; do sleep 1; done; kill 77572; pkill -f "[c]odemodems:quick"
$B --modem codemodems:joined5 --channel awgn --snr=-15,-12
