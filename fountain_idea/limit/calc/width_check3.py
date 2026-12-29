"""Widths of the 5-symbol 2-phase shape as explore/cpm.py:wave makes it at 8 kHz."""
import sys
import numpy as np
sys.path.insert(0, "/Users/rob/rob/repos/ham_radio/fountain_idea/explore")
import cpm
from engine import widths
from two import _rc5
for name, spec in (("2rc5 at 16", (2, 16, 8, _rc5, 5)), ("2rc5 at 17", (2, 17, 17, _rc5, 5))):
    cpm.KINDS[name] = spec; cpm.area.cache_clear(); v = np.random.default_rng(0).integers(0, 2, 600000); s = cpm.wave(name, v)
    print(f"{name:12} {8000 / spec[1]:6.1f} symbols/s: " + "; ".join(f"segment {seg}: {widths(s, 8000, seg)[0]:.0f} / {widths(s, 8000, seg)[1]:.0f} Hz" for seg in (1024, 4096, 8192)))
