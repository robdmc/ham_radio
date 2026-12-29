"""Width of each part from the frames as actually sent (known runs and opening included), 4096-sample Hann-windowed chunks averaged over messages,
beside today's 8hs2 measured the same way. Usage: partwidth.py PLAN [cut-off]"""
import sys
from pathlib import Path
import numpy as np
from scipy.signal import firwin
for p in (Path(__file__).resolve().parents[2] / "explore", Path(__file__).resolve().parents[1]):
    if str(p) not in sys.path: sys.path.insert(0, str(p))
from dense import stream3


def width_of(chunks):
    n = len(chunks[0]); P = np.mean([abs(np.fft.fft(c * np.hanning(n))) ** 2 for c in chunks], 0); fr = np.fft.fftfreq(n, 1 / 8000); cen = np.sum(fr * P) / P.sum(); o = np.argsort(abs(fr - cen)); f, q = abs(fr[o] - cen), P[o]
    c = np.cumsum(q); outside = np.maximum.accumulate(q[::-1])[::-1]; ok = np.flatnonzero(np.r_[outside[1:], 0] <= c / np.arange(1, len(q) + 1) * 10 ** -2.6)[0]; return 2 * f[ok], 2 * f[np.searchsorted(c, (1 - 10 ** -2.6) * c[-1])]


name = sys.argv[1]
if len(sys.argv) > 2: stream3.FIR = firwin(45, float(sys.argv[2]) * 8000 / 22, fs=8000)
m = getattr(stream3, name)(128); rng = np.random.default_rng(0); X = [m.send(rng.bytes(128)) for _ in range(300)]; t = stream3.modem.patient(128); Y = [t.send(rng.bytes(128)) for _ in range(300)]; ends = [p.at for p in m.parts[1:]] + [m.parts[-1].at + 40000]
for i, p in enumerate(m.parts):
    a, b = p.at, ends[i]; n = min(4096, 1 << int(np.log2(b - a))); starts = range(a + (b - a - n) // 2, a + (b - a - n) // 2 + 1) if b - a < 2 * n else range(a + 200, b - n - 200, n); ch = [x[s:s + n] for x in X for s in starts]; w = width_of(ch); pw = np.concatenate([abs(c) ** 2 for c in ch])
    print(f"part {i + 1} ({p.kind}), {len(ch)} chunks of {n} samples: by density {w[0]:.0f} Hz, by total power {w[1]:.0f} Hz, peak over mean {10 * np.log10(pw.max() / pw.mean()):.2f} dB")
for n, s in ((4096, 400), (4096, 8000), (4096, 20000)): w = width_of([y[s:s + n] for y in Y]); print(f"today (8hs2) from sample {s}, 300 chunks of {n}: by density {w[0]:.0f} Hz, by total power {w[1]:.0f} Hz")
