"""The width of the 8-phase filtered opening by the project's ground rule (26 dB down, both readings: power density and total power; the
spectrum as explore/compare.py:shape takes it: Welch, Hann, 1024-sample segments at 8 kHz, about 0 Hz), on many half-second pieces of the
stream as sent, beside today's signal cut into pieces of the same length at the same place and measured identically.
Usage (from the project folder): uv run --with numba --with numpy --with scipy python limit/dense/opening.py [messages]"""
import sys
from pathlib import Path
import numpy as np
from scipy.signal import welch, firwin
for p in (Path(__file__).resolve().parents[2] / "explore", Path(__file__).resolve().parents[1]):
    if str(p) not in sys.path: sys.path.insert(0, str(p))
from dense import stream3


def read(P, fr, about_zero=True):
    """(by density, by total power 99.75%, 99%) from a two-sided spectrum, as compare.py:shape (about 0 Hz) or widths4.py (about the centroid)."""
    cen = 0. if about_zero else np.sum(fr * P) / P.sum(); o = np.argsort(abs(fr - cen)); a, p = abs(fr[o] - cen), P[o]; c = np.cumsum(p); outside = np.maximum.accumulate(p[::-1])[::-1]
    ok = np.flatnonzero(np.r_[outside[1:], 0] <= c / np.arange(1, len(p) + 1) * 10 ** -2.6)[0]; return 2 * a[ok], 2 * a[np.searchsorted(c, (1 - 10 ** -2.6) * c[-1])], 2 * a[np.searchsorted(c, .99 * c[-1])]


def spectra(pieces, seg): return np.array([welch(x, 8000, "hann", seg, return_onesided=False, detrend=False)[1] for x in pieces]), np.fft.fftfreq(seg, 1 / 8000)


n = int(sys.argv[1]) if len(sys.argv) > 1 else 600; rng = np.random.default_rng(0); bodies = [rng.bytes(128) for _ in range(n)]; m = stream3.b06_45(128); t = stream3.modem.patient(128); L = m.parts[1].at
sets = {"8 phases filtered, the opening as sent (0 - 0.62 s)": [m.send(b)[:L] for b in bodies], "today's 8hs2, the same piece (0 - 0.62 s)": [t.send(b)[:L] for b in bodies]}
Y = [t.send(b) for b in bodies[:n]]; sets["today's 8hs2, a piece of the same length from 2 s on"] = [y[16000:16000 + L] for y in Y]; sets["today's 8hs2, from 5 s on"] = [y[40000:40000 + L] for y in Y]
stream3.FIR = firwin(45, .35 * 8000 / 22, fs=8000); m35 = stream3.b06_45(128); sets["8 phases filtered with cut-off 0.35, the opening (0 - 0.62 s)"] = [m35.send(b)[:L] for b in bodies]
print(f"{n} pieces of {L} samples ({L / 8000:.3f} s) each; width by density / by total power (99.75%) / 99%, Hz; in brackets the lowest and highest reading over 6 separate sixths of the pieces")
for seg in (1024, 4096):
    for name, pieces in sets.items():
        S, fr = spectra(pieces, seg); w = read(S.mean(0), fr); parts = [read(S[i::6].mean(0), fr) for i in range(6)]; w2 = read(S.mean(0), fr, False)
        print(f"  segments of {seg}: {name:62} {w[0]:4.0f} / {w[1]:4.0f} / {w[2]:4.0f}   [{min(q[0] for q in parts):.0f}-{max(q[0] for q in parts):.0f} / {min(q[1] for q in parts):.0f}-{max(q[1] for q in parts):.0f}]   about the centroid: {w2[0]:.0f} / {w2[1]:.0f}")
