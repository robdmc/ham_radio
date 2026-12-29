cd "$(dirname "$0")/../.."
S="uv run --with numba --with numpy --with scipy python limit/splice/pilot_sweep.py 2000 limit/splice/out/pilot_final.jsonl"
a=$(for s in 6 0 -6; do for c in awgn measured moderate disturbed; do echo $c:$s:40; done; done); b=$(for c in awgn measured moderate disturbed; do echo $c:-12:24; done)
$S best $a $b
$S b80r5_w60r5_o10 $(echo $a | tr ' ' '\n' | sed 's/:40/:24/') $b
$S best $(echo $b | sed 's/:24/:40/g')
