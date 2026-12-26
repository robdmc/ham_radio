"""Constant-power realisation: start tone k, sweep a bins per cell (|a| <= amax), frequency wrapped into the band, phase continuous.
Width holding 99% of power in units of B, then the energy-only ceiling for that many sweep rates."""
import numpy as np, sys
sys.path.insert(0, __import__("os").path.dirname(__import__("os").path.abspath(__file__))); import poly
rng = np.random.default_rng(7); OS = 32
def stream(N, amax, nsym, cubic=False):
    u = (np.arange(N * OS) + .5) / OS; out = []
    for _ in range(nsym):
        k = rng.integers(N); a = rng.integers(-amax, amax + 1) if amax else 0
        f = k + a * u
        if cubic: n = np.floor(u); f = k + a * n + 3 * rng.integers(N) * n * n            # arbitrary per-cell steps
        out.append(((f + N / 2) % N) - N / 2)
    return np.exp(2j * np.pi * np.cumsum(np.concatenate(out)) / (N * OS))
def width(z, N, share=.99):
    P = np.fft.fftshift(abs(np.fft.fft(z)) ** 2); fr = np.fft.fftshift(np.fft.fftfreq(len(z), 1 / (N * OS))) / N
    o = np.argsort(abs(fr)); cum = np.cumsum(P[o]) / P.sum(); return 2 * abs(fr[o][np.searchsorted(cum, share)])
print("N  sweeps  symbols bits | 99% width/B | energy-only ceiling bit/s at -9 -6 -3 0 3 dB (fading), using that width")
for N in (7, 13, 17):
    for amax in (0, 1, 2, 3, (N - 1) // 2):
        w = width(stream(N, amax, 3000), N); a = sorted({(x * pow(2, -1, N)) % N for x in range(-amax, amax + 1)})   # sample-phase slope c with 2c = a
        X = poly.family(N, 2 if amax else 1, a if amax else None)
        r = [poly.mi(X, 10 ** (s / 10) * 6, 1, 0, S=4000) for s in (-9, -6, -3, 0, 3)]
        print(f"{N:2} {2 * amax + 1:3} {len(X):6} {np.log2(len(X)):5.2f} | {w:5.2f} | " + " ".join(f"{500 / (N * max(w, 1)) * v:5.0f}" for v in r), flush=True)
    print(f"{N:2} third layer (arbitrary steps): 99% width {width(stream(N, (N - 1) // 2, 3000, True), N):.2f} B")
