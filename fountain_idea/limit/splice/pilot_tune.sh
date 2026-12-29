cd "$(dirname "$0")/../.."
S="uv run --with numba --with numpy --with scipy python limit/splice/pilot_sweep.py 1000 limit/splice/out/pilot_tune.jsonl"
export FAST=1
$S b60r5_w40r5_o20,b80r5_w40r5_o20,b120r5_w40r5_o20,b40r3_w40r5_o20,b60r3_w40r5_o20,b40r5_w40r5_o10,b40r5_w40r5_o40 disturbed:0:16 disturbed:6:16 awgn:0:16 awgn:6:16 disturbed:-6:16 awgn:-6:16
$S b40r5_w60r5_o20,b40r5_w80r5_o20,b40r5_w25r5_o20,b40r5_w80r10_o20,b40r5_w24r3_o20,b80r5_w40r5_o20,b40r5_w40r5_o40,b40r5_w40r5_o10 disturbed:-12:16 awgn:-12:16
