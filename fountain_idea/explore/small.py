"""Our modem at block sizes for compressed text: uv run explore/compare.py RECORDING.wav [...] --own explore/small.py --modes b12,b24,b48,b96"""
import cpm
MODEMS={f"b{n}":(lambda n=n:cpm.Cpm(n,16.)) for n in (12,24,48,96)}
