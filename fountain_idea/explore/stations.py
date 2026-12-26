# /// script
# requires-python = ">=3.11"
# dependencies = ["numpy", "scipy", "numba"]
# ///
"""Is the path library too kind? Compare it with WWV and CHU, which transmit around the clock whether or not anyone could decode them.

  uv run explore/stations.py RECORDING.wav [...]      48 kHz recordings centred on 5, 10, 15, 20 (WWV) or 3.33, 7.85, 14.67 MHz (CHU)
  STREAMS="k3gmq ubersdr.k3gmq.com 10000000" explore/survey.sh record explore/recordings/timestations 1     makes one

The carrier shows fading at one frequency. WWV's time code, sent 100 Hz either side of the carrier with the same keying, shows how
alike the path is 200 Hz apart (1 means no echoes worth noticing; two equal paths 2 ms apart average about 0.4). Everything is measured in 5 s pieces, the length of a library path, and the library and the simulated path
are measured the same way. "slow" is how much the mean power of whole pieces varies over the recording: fading that evened
frames leave out. Pieces with a weak carrier are counted but not measured, since noise would look like fading.
"""
import sys
from concurrent.futures import ProcessPoolExecutor
from functools import partial
from pathlib import Path
import numpy as np, scipy.fft as sf
import datac, paths

RATE, PIECE, FLOOR = 20, 5, 20        # samples per second of path; seconds; least carrier over noise in 20 Hz, dB


def measures(h):
    """Path at one frequency, at RATE -> (fading Hz, 5-95% swing dB)"""
    F = abs(sf.fft(h * np.hanning(len(h)))) ** 2; f = sf.fftfreq(len(h), 1 / RATE); F[abs(f) > 5] = 0; c = (F * f).sum() / F.sum(); p = abs(h) ** 2
    return 2 * np.sqrt((F * (f - c) ** 2).sum() / F.sum()), 10 * np.log10(np.percentile(p, 95) / np.percentile(p, 5))


def likeness(a, b): return abs(np.vdot(a, b)) / np.sqrt(np.sum(abs(a) ** 2) * np.sum(abs(b) ** 2))


def line(X, n, fs, f):
    """The band +-RATE/2 round f, as complex samples at RATE."""
    m = n * RATE // fs; k = np.arange(-(m // 2), m - m // 2); Y = np.zeros(m, complex); Y[k % m] = X[(k + round(f * n / fs)) % n]; return sf.ifft(Y) * m / n


def one(rec):
    x, fs, centre, t0 = datac.load(rec); n = len(x) // fs * fs; X = sf.fft(x[:n]); q = abs(X[np.arange(-20 * n // fs, 20 * n // fs)]); f0 = (q.argmax() - 20 * n // fs) * fs / n
    c = line(X, n, fs, f0); noise = np.median([np.median(abs(line(X, n, fs, f0 + d)) ** 2) / np.log(2) for d in (-350, -300, -250, 250, 300, 350)]); L = RATE * PIECE; rows, power = [], []
    a, b = (line(X, n, fs, f0 + d) for d in (-100, 100))
    for i in range(0, len(c) - L + 1, L):
        p = np.mean(abs(c[i:i + L]) ** 2); power.append(p)
        if p < noise * 10 ** (FLOOR / 10): continue
        a1, b1 = a[i:i + L], b[i:i + L]; ok = min(np.mean(abs(a1) ** 2), np.mean(abs(b1) ** 2)) > noise * 10 ** 1.3
        rows.append((*measures(c[i:i + L]), likeness(a1, b1) if ok else np.nan))
    s = 10 * np.log10(np.array(power)); return Path(rec).name.split("_")[0] + f" {centre / 1e6:g}", len(power), 10 * np.log10(np.median(power) / noise), np.array(rows).reshape(-1, 3), s.std()


def replayed(kind, seed):
    """The same measures from the library or the simulated path, sent three steady carriers 100 Hz apart."""
    n = PIECE * 8000; t = np.arange(n) / 8000
    a, c, b = (line(sf.fft(paths.THROUGH[kind](np.exp(2j * np.pi * f * t), np.random.default_rng(seed))[:n]), n, 8000, f)[2:-2] for f in (-100, 0, 100))
    return *measures(c), likeness(a, b)


def main():
    recs = sys.argv[1:] or sys.exit(__doc__); print(f"{'':18}{'pieces':>7}{'used':>6}{'dB over noise':>14} | fading Hz: 10% 50% 90% | swing dB: 10% 50% 90% | likeness 200 Hz apart: 10% 50% 90% (pieces) | slow, dB")
    q = lambda v: " ".join(f"{a:5.2f}" for a in np.nanpercentile(v, (10, 50, 90))) if np.isfinite(v).any() else "    -    -    -"
    with ProcessPoolExecutor(5) as pool:
        got = list(pool.map(one, recs))
        for name, n, snr, r, slow in got:
            print(f"{name:18}{n:7}{len(r):6}{snr:14.0f} | " + (" | ".join(q(r[:, k]) for k in range(3)) + f" ({np.isfinite(r[:, 2]).sum()}) | {slow:.1f}" if len(r) else "too weak"))
        good = [r for _, _, _, r, _ in got if len(r)]
        if good: print(f"{'stations, evenly':18}{'':27} | " + " | ".join(q(np.concatenate([np.random.default_rng(0).choice(r[np.isfinite(r[:, k]), k], 500) for r in good if np.isfinite(r[:, k]).any()])) for k in range(3)))
        for kind in ("measured", "simulated"):
            r = np.array(list(pool.map(partial(replayed, kind), range(400), chunksize=20))); print(f"{kind:18}{400:7}{'':20} | " + " | ".join(q(r[:, k]) for k in range(3)))


if __name__ == "__main__": main()
