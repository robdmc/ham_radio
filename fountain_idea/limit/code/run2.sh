cd /Users/rob/rob/repos/ham_radio/fountain_idea/limit/code
P="uv run --with numba --with numpy --with scipy python"
for e in -4 0 3 -7; do $P bpsk.py $e 60 now nowe g11 g11e; done
