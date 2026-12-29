cd /Users/rob/rob/repos/ham_radio/fountain_idea/limit/code; P="uv run --with numba --with numpy --with scipy python"
for v in now g11 split:.3:2:now; do $P trace_bench.py out/fix15.jsonl awgn -15 7000:7012 $v 10 0 weakfix=.33 from=10.5; done
for v in now g11; do $P trace_bench.py out/fix18.jsonl awgn -18 7000:7010 $v 10 0 weakfix=.33 from=21 longest=80; done
for o in "" honest=0 honest=1 rounds=8; do $P trace_bench.py out/knobs9.jsonl awgn -9 7000:7016 now 10 0 from=4 $o; done
for o in "" honest=0 honest=1 rounds=8; do $P trace_bench.py out/knobs3.jsonl awgn -3 7000:7020 now 10 0 from=2.1 $o; done
