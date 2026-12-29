cd /Users/rob/rob/repos/ham_radio/fountain_idea/limit/code; P="uv run --with numba --with numpy --with scipy python"
while pgrep -f "now/only3" >/dev/null; do sleep 2; done; pkill -f q2.sh; sleep 1; pkill -f out/tail15.jsonl
for s in -6 -9 -3; do for o in "" honest=0 honest=1 rounds=1 rounds=8; do $P trace_bench.py out/knobs.jsonl awgn $s 7000:7020 now 10 0 $o; done; done
for o in honest=0 honest=1 rounds=8 back=.8 rounds=1; do $P trace_bench.py out/knobs.jsonl awgn -15 7000:7012 now 10 0 $o from=11; done
