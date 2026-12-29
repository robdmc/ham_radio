"""Width of the 2-phase kinds as the project's own generator (explore/cpm.py:wave) makes them at 8 kHz; same rule as limit/scratch/widths4.py."""
import sys
import numpy as np
sys.path.insert(0, "/Users/rob/rob/repos/ham_radio/fountain_idea/explore")
import cpm
from engine import widths
hs = cpm.KINDS["8hs2"][3]; rc3 = lambda t: np.where(abs(t) < 1.5, 1 + np.cos(2 * np.pi * t / 3), 0)
for name, spec in (("8hs2", cpm.KINDS["8hs2"]), ("2hs20", (2, 20, 10, hs, 2)), ("2rc3 at 20", (2, 20, 10, rc3, 3)), ("2rc3 at 19", (2, 19, 19, rc3, 3)), ("4hs28", (4, 28, 7, hs, 2)), ("8hs2 at 22 (unfiltered)", (8, 22, 11, hs, 2))):
    cpm.KINDS[name] = spec; cpm.area.cache_clear(); v = np.random.default_rng(0).integers(0, spec[0], 300000); s = cpm.wave(name, v); w = widths(s, 8000, 4096)
    print(f"{name:26} {8000 / spec[1]:6.1f} symbols/s: 26 dB width by density {w[0]:.0f} Hz, by total power {w[1]:.0f} Hz, 99% {w[2]:.0f} Hz")
