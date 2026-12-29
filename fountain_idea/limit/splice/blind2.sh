cd "$(dirname "$0")/../.."
B="uv run --with numba --with numpy --with scipy python limit/splice/blind.py"; O=limit/splice/out
$B $O/blind.jsonl 40 0 eight 20-50,10-50 awgn:-12 disturbed:-12 awgn:-15 disturbed:-15
LONG=1 $B $O/blind_long.jsonl 40 0 eight 20-40,20-60,10-40,10-60 awgn:-12 disturbed:-12 awgn:-15 disturbed:-15
S="uv run --with numba --with numpy --with scipy python limit/splice/blind.py $O/blind.jsonl 40 10"
$S eight,spliced 20-40,10-40,20-60,10-60 disturbed:-12 awgn:-12 disturbed:-6 awgn:-6
