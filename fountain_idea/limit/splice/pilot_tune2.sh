cd "$(dirname "$0")/../.."
S="uv run --with numba --with numpy --with scipy python limit/splice/pilot_sweep.py 1000 limit/splice/out/pilot_tune.jsonl"
export FAST=1
cells=$(for s in 0 6 -6 -12; do for c in awgn disturbed moderate measured; do echo $c:$s:16; done; done)
$S b80r5_w60r5_o10,b60r5_w60r5_o10,a40r5_b80r5_w80r5_o10 $cells
