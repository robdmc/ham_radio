"""The chosen stream as sent: where each part starts and ends, its known symbols, its peak over mean and both 26 dB widths, and the same
in a window around each join. Usage (from the project folder): uv run --with numba --with numpy --with scipy python limit/dense/join.py b06_45"""
import sys
from pathlib import Path
import numpy as np
for p in (Path(__file__).resolve().parents[2] / "explore", Path(__file__).resolve().parents[1]):
    if str(p) not in sys.path: sys.path.insert(0, str(p))
from dense import stream3
sys.path.append(str(Path(__file__).resolve().parents[1] / "calc"))      # last, so that calc/final.py does not hide the final package
from engine import widths
from final.modem import stream
name = sys.argv[1] if len(sys.argv) > 1 else "b06_45"; m = getattr(stream3, name)(128); rng = np.random.default_rng(0); X = [m.send(rng.bytes(128)) for _ in range(60)]; peak = max(abs(x).max() for x in X) ** 2
print(f"plan {name}: {[(p.kind, round(p.at / 8000, 4)) for p in m.parts]}; first possible try {m.first:.2f} s; whole stream peak over mean {10 * np.log10(peak / np.mean([np.mean(abs(x[:int(8000 * 8)]) ** 2) for x in X])):.2f} dB over the first 8 s")
ends = [p.at for p in m.parts[1:]] + [len(X[0])]
for i, p in enumerate(m.parts):
    a, b = p.at, min(ends[i], p.at + 8000 * 12); kn = m.known[p.k0:p.k0 + p.n]; runs = np.flatnonzero(np.diff(np.r_[0, kn.astype(int)]) == 1); seg = np.concatenate([x[a + 100:b - 100] for x in X]); pw = abs(seg) ** 2
    n_sym = (ends[i] - p.at) // p.sps if i + 1 < len(m.parts) else p.n; gaps = np.diff(runs[runs < n_sym])
    print(f"part {i + 1}: {p.kind}: {p.M} phases, {p.sps} samples a symbol ({8000 / p.sps:.1f}/s), filtered {i < m.filtered}; samples {a}..{ends[i]} = {a / 8000:.4f}..{ends[i] / 8000:.4f} s, {n_sym} symbols"
          + (" (to the end of the stream)" if i + 1 == len(m.parts) else "") + f"; known: first run {int(np.argmin(kn))} symbols, then runs of 5 starting every {gaps.min() if len(gaps) else 0}-{gaps.max() if len(gaps) else 0} symbols (mean {gaps.mean() if len(gaps) else 0:.1f}), share {kn[:n_sym].mean():.3f}"
          + f"; peak over mean of the part {10 * np.log10(pw.max() / pw.mean()):.2f} dB, its peak against the stream's {10 * np.log10(pw.max() / peak):+.2f} dB, mean power against the stream's peak {10 * np.log10(pw.mean() / peak):+.2f} dB")
    v = np.random.default_rng(1).integers(0, p.M, 300000); s = stream.wave(p.kind, v); s = (np.convolve(s, stream3.FIR, "same") if i < m.filtered else s)[2000:-2000]; w = [widths(s, 8000, g) for g in (1024, 4096, 8192)]
    print(f"        steady state (300000 random symbols): by density {w[0][0]:.0f} / {w[1][0]:.0f} / {w[2][0]:.0f} Hz, by total power {w[0][1]:.0f} / {w[1][1]:.0f} / {w[2][1]:.0f} Hz, peak over mean {10 * np.log10((abs(s) ** 2).max() / np.mean(abs(s) ** 2)):.2f} dB")


def width_of(chunks):
    """The 26 dB rule on the average of the Hann-windowed spectra of equally long chunks (one per message), so no chunk's edge splatters."""
    n = len(chunks[0]); P = np.mean([abs(np.fft.fft(c * np.hanning(n))) ** 2 for c in chunks], 0); fr = np.fft.fftfreq(n, 1 / 8000); cen = np.sum(fr * P) / P.sum(); o = np.argsort(abs(fr - cen)); f, q = abs(fr[o] - cen), P[o]
    c = np.cumsum(q); outside = np.maximum.accumulate(q[::-1])[::-1]; ok = np.flatnonzero(np.r_[outside[1:], 0] <= c / np.arange(1, len(q) + 1) * 10 ** -2.6)[0]; return 2 * f[ok], 2 * f[np.searchsorted(c, (1 - 10 ** -2.6) * c[-1])]


X = X + [m.send(rng.bytes(128)) for _ in range(240)]
for half in (2048, 1024):
    for label, at in [(f"join {i + 1} -> {i + 2} at {p.at / 8000:.4f} s", p.at) for i, p in enumerate(m.parts[1:])] + [(f"control: inside part {i + 1} at {(p.at + q.at) / 16000:.2f} s", (p.at + q.at) // 2) for i, (p, q) in enumerate(zip(m.parts, m.parts[1:])) if q.at - p.at > 4 * half] + [("control: inside the last part", m.parts[-1].at + 20000)]:
        ch = [x[at - half:at + half] for x in X]; pw = np.concatenate([abs(c) ** 2 for c in ch]); w = width_of(ch)
        print(f"{label:38} window {2 * half / 8000:.3f} s, {len(X)} messages: by density {w[0]:.0f} Hz, by total power {w[1]:.0f} Hz; peak over mean {10 * np.log10(pw.max() / pw.mean()):.2f} dB; peak against the stream's {10 * np.log10(pw.max() / peak):+.2f} dB; lowest envelope {np.sqrt(pw.min() / peak):.2f}")
t = stream3.modem.patient(128); Y = [t.send(rng.bytes(128)) for _ in range(300)]
for half in (2048, 1024): w = width_of([y[8000 - half:8000 + half] for y in Y]); print(f"{'control: today (8hs2), at 1.00 s':38} window {2 * half / 8000:.3f} s, 300 messages: by density {w[0]:.0f} Hz, by total power {w[1]:.0f} Hz")
