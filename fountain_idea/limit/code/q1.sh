cd /Users/rob/rob/repos/ham_radio/fountain_idea/limit/code; P="uv run --with numba --with numpy --with scipy python"
while pgrep -f "x18.jsonl" >/dev/null; do sleep 2; done
$P trace.py out/x18.jsonl -18 22 1.05 2000:2010 g11 16 2 longest=80
