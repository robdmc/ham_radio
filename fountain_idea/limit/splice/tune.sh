cd /Users/rob/rob/repos/ham_radio/fountain_idea
FAST=1 uv run --with numba --with numpy --with scipy python limit/splice/sweep.py 5000 16 limit/splice/out/tune.jsonl t25,t35,t50,t70,two disturbed:-12 awgn:-15,-6,-9,-12 measured:-12,-6 moderate:-12 disturbed:-6 awgn:-3
