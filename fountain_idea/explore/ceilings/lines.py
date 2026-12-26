"""Straight paths across the sheet with no wrap: start tone k0, end tone k1, constant power. N*N symbols per N cells.
Optionally a middle point too (curved paths). Ceilings by mutual information; width from a random continuous stream."""
import numpy as np, itertools, sys
sys.path.insert(0, __import__("os").path.dirname(__import__("os").path.abspath(__file__))); import poly
rng = np.random.default_rng(9); OS = 32
def paths(N, curved, step=1):
    u = (np.arange(N * OS) + .5) / OS / N; out = []                  # 0..1 across the symbol
    pts = range(0, N, step)
    for c in itertools.product(pts, repeat=3 if curved else 2):
        k0, k1 = c[0], c[-1]; f = k0 + (k1 - k0) * u
        if curved: f = f + (c[1] - (k0 + k1) / 2) * 4 * u * (1 - u)      # passes through the middle tone at half time
        out.append(f - (N - 1) / 2)
    return np.array(out)
def waves(F, N): return np.exp(2j * np.pi * np.cumsum(F, 1) / (N * OS))
def width(F, N, nsym=3000):
    f = F[rng.integers(0, len(F), nsym)].ravel(); z = np.exp(2j * np.pi * np.cumsum(f) / (N * OS))
    P = np.fft.fftshift(abs(np.fft.fft(z)) ** 2); fr = np.fft.fftshift(np.fft.fftfreq(len(z), 1 / (N * OS))) / N
    o = np.argsort(abs(fr)); cum = np.cumsum(P[o]) / P.sum(); return 2 * abs(fr[o][np.searchsorted(cum, .99)])
print("family | symbols bits | 99% width/B | worst, median correlation | ceiling bit/s at -9 -6 -3 0 3 dB (fading): energy-only, then phase known")
for N, curved, step in ((7, 0, 1), (7, 1, 1), (8, 0, 1), (13, 0, 1), (13, 0, 2), (13, 1, 2), (4, 0, 1), (4, 1, 1), (5, 1, 1)):
    F = paths(N, curved, step); W = waves(F, N); w = width(F, N)
    X = W.reshape(len(W), 2 * N, OS // 2).mean(2) * np.sqrt(.5)                     # 2 samples per cell, noise white per sample: energy N total
    X = X / np.sqrt((abs(X) ** 2).sum(1, keepdims=True)) * np.sqrt(N)
    G = abs(X @ X.conj().T) / N; off = G[~np.eye(len(G), dtype=bool)]
    r = [[poly.mi(X, 10 ** (s / 10) * 6, 1, c, S=3000 if len(X) > 400 else 5000) for s in (-9, -6, -3, 0, 3)] for c in (0, 1)]
    print(f"N={N:2} {'curved' if curved else 'straight'} step {step} | {len(X):5} {np.log2(len(X)):5.2f} | {w:4.2f} | {off.max():.2f} {np.median(off):.2f} | "
          + " ".join(f"{500 / (N * max(w, 1)) * v:4.0f}" for v in r[0]) + "  |  " + " ".join(f"{500 / (N * max(w, 1)) * v:4.0f}" for v in r[1]), flush=True)
