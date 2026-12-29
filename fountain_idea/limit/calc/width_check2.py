"""How close to the 26 dB line the first skirt lobe of the 2-phase half-sine shape sits, by spectral resolution."""
import sys
import numpy as np
from scipy.signal import welch
sys.path.insert(0, "/Users/rob/rob/repos/ham_radio/fountain_idea/explore")
import cpm
from engine import widths
hs = cpm.KINDS["8hs2"][3]; rc3 = lambda t: np.where(abs(t) < 1.5, 1 + np.cos(2 * np.pi * t / 3), 0); g4 = None
for name, spec in (("2hs20", (2, 20, 10, hs, 2)), ("2rc3 at 20", (2, 20, 10, rc3, 3)), ("8hs2", cpm.KINDS["8hs2"])):
    cpm.KINDS[name] = spec; cpm.area.cache_clear(); v = np.random.default_rng(0).integers(0, spec[0], 600000); s = cpm.wave(name, v)
    for seg in (1024, 2048, 4096, 8192):
        fr, P = welch(s, 8000, "hann", seg, return_onesided=False, detrend=False); inside = abs(fr) <= 250; out = abs(fr) > 250; lvl = 10 * np.log10(P[out].max() / P[inside].mean()); w = widths(s, 8000, seg)
        print(f"{name:12} segment {seg:5}: width by density {w[0]:4.0f} Hz, by total power {w[1]:4.0f}; highest density outside +-250 Hz is {lvl:6.2f} dB against the mean inside, at {abs(fr[out][P[out].argmax()]):.0f} Hz")
