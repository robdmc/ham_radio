"""Width of the signal around the join: many joins, half a second either side."""
import sys; sys.path[:0] = ["limit/calc", "limit", "explore"]
import numpy as np
from engine import widths
from splice import modems, cpms
rng = np.random.default_rng(0); m = modems.built("t35"); at = m.parts[1].at; W = [m.send(rng.bytes(128))[at - 512:at + 512] for _ in range(300)]
print("spectrum of 0.128 s windows centred on the join, and of the same windows well inside each part (Hann, 1024 points)")
def width(X):
    P = np.mean([abs(np.fft.fft(x * np.hanning(1024))) ** 2 for x in X], 0); f = np.fft.fftfreq(1024, 1 / 8000); o = np.argsort(abs(f)); a, p = abs(f[o]), P[o]; c = np.cumsum(p); out = np.maximum.accumulate(p[::-1])[::-1]
    return 2 * a[np.flatnonzero(np.r_[out[1:], 0] <= c / np.arange(1, 1025) * 10 ** -2.6)[0]], 2 * a[np.flatnonzero(c[-1] - c <= c[-1] * 10 ** -2.6)[0]]
sends = [m.send(rng.bytes(128)) for _ in range(300)]
for name, s in (("8 phases", at - 8000), ("join", at - 512), ("2 phases", at + 8000)): print(name, "%.0f Hz by density, %.0f Hz holding all but -26 dB of the power" % width([x[s:s + 1024] for x in sends]))
