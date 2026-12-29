"""Check 3: peak and width. Width as explore/compare.py:shape (Welch, Hann, 1024 samples at 8 kHz, about 0 Hz); density: all outside is 26 dB below the inside's mean density; total: all outside together is 26 dB below the whole.
Pieces are averaged segment by segment, never glued, so that no made-up jump widens them."""
import sys; sys.path[:0] = ["limit", "explore"]
import numpy as np, bench
from scipy.signal import welch
from referee import mods

def spectrum(pieces, seg=1024): return np.mean([welch(w, 8000, "hann", seg, return_onesided=False, detrend=False)[1] for w in pieces], 0)
def width(P):
    fr = np.fft.fftfreq(len(P), 1 / 8000); o = np.argsort(abs(fr), kind="stable"); a, p = abs(fr[o]), P[o]; c = np.cumsum(p); q = 10 ** -2.6; out = np.maximum.accumulate(p[::-1])[::-1]
    ok = np.flatnonzero(np.r_[out[1:], 0] <= c / np.arange(1, len(p) + 1) * q)[0]; return 2 * a[ok], 2 * a[np.searchsorted(c, (1 - q) * c[-1])], 2 * a[np.searchsorted(c, .99 * c[-1])]

rng = np.random.default_rng(77); B = [rng.bytes(128) for _ in range(60)] + [bytes(128), b"\xff" * 128, b"\x55" * 128, (b"CQ CQ CQ DE TEST " * 9)[:128]]; X = {}
for name in ("claimed", "today", "newer"):
    m = getattr(mods, name)(128); X[name] = [np.asarray(m.send(b)) for b in B]; e = np.array([abs(x) for x in X[name]]); x = X[name]
    print(f"{name}: {len(B)} messages of {len(x[0]) / 8000:.2f} s; envelope min {e.min():.6f} max {e.max():.6f}; peak/average {10 * np.log10((e ** 2).max() / (e ** 2).mean()):.4f} dB; largest phase step between samples {max(abs(np.angle(v[1:] * v[:-1].conj())).max() for v in x) * 8000 / 2 / np.pi:.0f} Hz")
    if name == "newer": print("   first 4.45 s alone: peak/average", 10 * np.log10((e[:, :35600] ** 2).max() / (e[:, 100:35600] ** 2).mean()), "dB")
at = 4.42125
def row(label, cut, pick=slice(None)): print(f"{label:34s}" + " | ".join(f"{n}: " + "/".join(f"{v:.0f}" for v in width(spectrum([cut(x) for x in X[n][pick]]))) + "  fine " + "/".join(f"{v:.0f}" for v in width(spectrum([cut(x) for x in X[n][pick]], 4096))[:2]) for n in X), flush=True)
s = lambda a, b: (lambda x: x[round(a * 8000):round(b * 8000)])
print("width Hz: density/total/99%, 1024-sample segments; fine: 4096-sample segments, density/total")
row("0 - 4.42 s", s(0, at)); row("across the join, +-0.26 s", s(at - .26, at + .26)); row("across the join, +-0.5 s", s(at - .5, at + .5)); row("4.45 - 15 s", s(4.45, 15)); row("15 - 38 s", s(15, 38))
for t in (5, 20, 40): row(f"message cut at {t} s, 64 messages", s(0, t))
for t in (5, 20): row(f"with the hard start and stop, {t} s", lambda x: np.r_[np.zeros(1024), x[:t * 8000], np.zeros(1024)])
print("one message at a time, cut at 5/20/40 s: range of the density / total reading over messages")
for n in X:
    for t in (5, 20, 40): w = np.array([width(spectrum([x[:t * 8000]]))[:2] for x in X[n]]); print(f"  {n} {t} s: {w[:, 0].min():.0f}-{w[:, 0].max():.0f}, median {np.median(w[:, 0]):.0f} / {w[:, 1].min():.0f}-{w[:, 1].max():.0f}, median {np.median(w[:, 1]):.0f}; over 500: {np.mean(w[:, 0] > 500):.0%}")
