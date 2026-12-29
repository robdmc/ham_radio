cd /Users/rob/rob/repos/ham_radio/fountain_idea/limit/code; P="uv run --with numba --with numpy --with scipy python"
while pgrep -f "out/fa1" >/dev/null; do sleep 2; done
for v in now/1 now/w1 now/only3 now/3 now/w3; do $P trace_bench.py out/tail15.jsonl awgn -15 7000:7012 $v 10 0 from=11; done
