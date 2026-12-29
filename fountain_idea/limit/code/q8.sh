cd /Users/rob/rob/repos/ham_radio/fountain_idea/limit/code; P="uv run --with numba --with numpy --with scipy python"
for v in now g11; do $P trace_bench.py out/fix18.jsonl awgn -18 7000:7010 $v 10 0 weakfix=.33 from=24 longest=80; done
