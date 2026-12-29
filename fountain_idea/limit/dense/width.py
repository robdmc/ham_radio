"""Widths (26 dB rule, both readings, three resolutions) and peak over mean of the dense shapes exactly as sent: explore/cpm.py:wave at 8 kHz,
then the transmit filter of modems.py. Same rule as limit/scratch/widths4.py and explore/compare.py:shape."""
import sys
import numpy as np
sys.path.insert(0, "/Users/rob/rob/repos/ham_radio/fountain_idea/explore"); sys.path.insert(0, "../calc")
import cpm
from engine import widths
sys.path.insert(0, ".."); from dense import modems
rect = lambda t: np.where(abs(t) < .5, 1., 0)
cases = [("today 8hs2", (8, 30, 10, modems.hs, 2), None)] + [(f"8 phases, 22 samples, filter cut {c}", (8, 22, 11, modems.hs, 2), modems.low(22, 2, c)) for c in (.45, .4, .35, .3)] + \
        [(f"8 phases, 23 samples, filter cut {c}", (8, 23, 23, modems.hs, 2), modems.low(23, 2, c)) for c in (.45,)] + [(f"8 phases, 24 samples, filter cut {c}", (8, 24, 8, modems.hs, 2), modems.low(24, 2, c)) for c in (.45, .6)] + \
        [(f"8 phases rectangular, 25 samples, filter cut {c}", (8, 25, 5, rect, 2), modems.low(25, 2, c)) for c in (.45, .4)] + [(f"8 phases rectangular, 24 samples, filter cut {c}", (8, 24, 8, rect, 2), modems.low(24, 2, c)) for c in (.4, .35)] + \
        [(f"16 phases, 22 samples, filter cut {c}", (16, 22, 11, modems.hs, 2), modems.low(22, 2, c)) for c in (.35,)]
for name, spec, fir in cases:
    cpm.KINDS["x"] = spec; cpm.area.cache_clear(); v = np.random.default_rng(0).integers(0, spec[0], 400000); s = cpm.wave("x", v)
    if fir is not None: s = np.convolve(s, fir, "same")
    s = s[2000:-2000]; p = abs(s) ** 2; w = [widths(s, 8000, seg) for seg in (1024, 4096, 8192)]
    print(f"{name:48} {8000 / spec[1]:6.1f}/s  peak over mean {10 * np.log10(p.max() / p.mean()):.2f} dB  by density {w[0][0]:.0f} / {w[1][0]:.0f} / {w[2][0]:.0f} Hz  by total power {w[0][1]:.0f} / {w[1][1]:.0f} / {w[2][1]:.0f} Hz", flush=True)
