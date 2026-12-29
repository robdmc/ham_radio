"""Widths of the long-pulse shapes as the receiver's own generator sends them at 8 kHz: a long random run at three resolutions, and half-second
pieces of real frames by the project's measure (Welch, Hann, 1024-sample segments, about 0 Hz) beside today's signal measured identically.
Usage (from the project folder): uv run --with numba --with numpy --with scipy python limit/shape/width5.py"""
import sys, importlib.util
from pathlib import Path
import numpy as np
from scipy.signal import welch
for p in (Path(__file__).resolve().parents[2] / "explore", Path(__file__).resolve().parents[1]):
    if str(p) not in sys.path: sys.path.insert(0, str(p))
from shape import kinds
from nonbin.modem import stream
spec = importlib.util.spec_from_file_location("engine", str(Path(__file__).resolve().parents[1] / "calc" / "engine.py")); engine = importlib.util.module_from_spec(spec); spec.loader.exec_module(engine)


def read(P, fr):
    o = np.argsort(abs(fr)); a, p = abs(fr[o]), P[o]; c = np.cumsum(p); outside = np.maximum.accumulate(p[::-1])[::-1]; ok = np.flatnonzero(np.r_[outside[1:], 0] <= c / np.arange(1, len(p) + 1) * 10 ** -2.6)[0]
    return 2 * a[ok], 2 * a[np.searchsorted(c, (1 - 10 ** -2.6) * c[-1])]


rng = np.random.default_rng(0); bodies = [rng.bytes(128) for _ in range(300)]
for name, fac in (("8hs2", kinds.nb), ("8g27", kinds.g27), ("8g24", kinds.g24), ("8g28", kinds.g28)):
    M, sps, *_ = stream.KINDS[name]; s = stream.wave(name, np.random.default_rng(0).integers(0, M, 300000))[2000:-2000]; w = [engine.widths(s, 8000, g) for g in (1024, 4096, 8192)]; m = fac(128); X = [m.send(b) for b in bodies]; line = []
    for at in (0, 16000, 40000):
        for seg in (1024, 4096):
            S = np.array([welch(x[at:at + 4950], 8000, "hann", seg, return_onesided=False, detrend=False)[1] for x in X]); r = read(S.mean(0), np.fft.fftfreq(seg, 1 / 8000)); line.append(f"{r[0]:.0f}/{r[1]:.0f}")
    print(f"{name}: {8000 / sps:.1f}/s; long run by density {w[0][0]:.0f} / {w[1][0]:.0f} / {w[2][0]:.0f} Hz, by total power {w[0][1]:.0f} / {w[1][1]:.0f} / {w[2][1]:.0f} Hz; power {abs(s).min() ** 2:.3f}-{abs(s).max() ** 2:.3f}; "
          f"0.62 s pieces of 300 frames (density/total; segments 1024, 4096) at 0 s: {line[0]}, {line[1]}; at 2 s: {line[2]}, {line[3]}; at 5 s: {line[4]}, {line[5]}", flush=True)
