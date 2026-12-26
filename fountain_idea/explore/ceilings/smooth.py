"""Frequency paths built from polynomials with boundary conditions, at constant power.
A path runs between knots (tones 0..N-1, one bin apart). K = cells between knots (cell = 1/(N bins)).
join: 'jump' (each symbol picks its own start tone) or 'link' (starts where the last ended).
interp: how it gets from start to end.  bubble: optional middle tone, via a shape that is zero at both ends.
Widths in units of the nominal band (N bins): 99% of power; 99.75% (out-of-band total 26 dB down); density 26 dB below in-band mean.
Ceilings: genie-aided per-interval mutual information (a lower bound on the rate with memory), fading constant per interval."""
import numpy as np, itertools, sys
sys.path.insert(0, __import__("os").path.dirname(__import__("os").path.abspath(__file__))); import poly
rng = np.random.default_rng(11); OS = 16
S3 = lambda x: 3 * x**2 - 2 * x**3
S5 = lambda x: 6 * x**5 - 15 * x**4 + 10 * x**3
INTERP = {"lin": lambda x: x, "cubic": S3, "quintic": S5}
BUB = {"par": lambda x: 4 * x * (1 - x), "c1": lambda x: 16 * x**2 * (1 - x)**2, "c2": lambda x: 64 * x**3 * (1 - x)**3, "sin": lambda x: np.sin(np.pi * x)}
def seg(N, K, k0, k1, km, ik, bk, glide=1.0):
    x = (np.arange(int(round(K * OS))) + .5) / (K * OS)
    if ik.startswith("asin"):
        A = (N - 1) / 2 + float(ik[4:] or 0); t0, t1 = np.arcsin((k0 - (N - 1) / 2) / A), np.arcsin((k1 - (N - 1) / 2) / A)
        f = A * np.sin(t0 + (t1 - t0) * x) + (N - 1) / 2
    else: f = k0 + (k1 - k0) * INTERP[ik](np.minimum(x / glide, 1))
    if bk: f = f + (km - (k0 + k1) / 2) * BUB[bk](x)
    return f - (N - 1) / 2
def stream(N, K, join, ik, bk, glide, nsym=4000):
    out = []; k0 = rng.integers(N)
    for _ in range(nsym):
        if join == "jump": k0 = rng.integers(N)
        k1 = k0 if join == "tone" else rng.integers(N); out.append(seg(N, K, k0, k1, rng.integers(N), ik, bk, glide)); k0 = k1 if join != "tone" else rng.integers(N)
    return np.exp(2j * np.pi * np.cumsum(np.concatenate(out)) / (N * OS))
def psd(z, unit, L=64):                    # unit: samples per 1/(nominal band)
    n = int(L * unit); w = np.hanning(n); P = np.zeros(n)
    for i in range(0, len(z) - n, n // 2): P += abs(np.fft.fft(z[i:i + n] * w)) ** 2
    return np.fft.fftshift(np.fft.fftfreq(n, 1 / unit)), np.fft.fftshift(P)
def widths(z, unit):
    fr, P = psd(z, unit); o = np.argsort(abs(fr)); a = abs(fr[o]); p = P[o]; cum = np.cumsum(p) / p.sum()
    w99, w9975 = 2 * a[np.searchsorted(cum, .99)], 2 * a[np.searchsorted(cum, .9975)]
    outmax = np.maximum.accumulate(p[::-1])[::-1]; df = fr[1] - fr[0]
    inside = np.cumsum(p) / (np.arange(len(p)) + 1)                      # mean density inside |f| <= a
    ok = np.nonzero(np.r_[outmax[1:], 0] <= inside * 10 ** -2.6)[0]
    return w99, w9975, 2 * a[ok[0]]
def ceiling(N, K, join, ik, bk, glide, snr, w, coherent, S=800):
    rho = 10 ** (snr / 10) * 6 * w; tot = []
    starts = [None] if join == "jump" else range(N)
    for k0 in starts:
        c = [(a, b, m) for a in (range(N) if k0 is None else [k0]) for b in ([None] if join == "tone" else range(N)) for m in (range(N) if bk else [0])]
        if join == "tone": c = [(a, a, 0) for a in range(N)]
        F = np.array([seg(N, K, a, b, m, ik, bk, glide) for a, b, m in c]); W = np.exp(2j * np.pi * np.cumsum(F, 1) / (N * OS))
        X = W.reshape(len(W), -1, 4).mean(2); X = X / np.sqrt((abs(X) ** 2).sum(1, keepdims=True)) * np.sqrt(K)
        tot.append(poly.mi(X, rho, 1, coherent, S=S if k0 is not None else 4000, chunk=400)); 
        if join == "tone": break
    return 500 / (K * w) * np.mean(tot)
def bpsk_fade(es, n=200000):
    g = rng.exponential(1, n); return 1 - np.mean(np.logaddexp(0, -4 * np.sqrt(es * g) * (np.sqrt(es * g) + rng.normal(0, np.sqrt(.5), n)))) / np.log(2)
if __name__ == "__main__":
    SN = (-6, 0, 3)
    print("family | symbols/interval | widths: 99%  99.75%  dens26 | ceilings bit/s at -6 0 3 dB, sized by 99% width: energy-only ; phase known || sized by dens26 width: energy-only ; phase known", flush=True)
    # MSK and GMSK references (loss vs MSK assumed 0.5 dB for BT 0.3, 0.15 dB for BT 0.5)
    b = np.repeat(rng.integers(0, 2, 40000) * 2 - 1., OS)
    for name, bt, loss in (("MSK", None, 0), ("GMSK BT 0.5", .5, .15), ("GMSK BT 0.3", .3, .5)):
        f = b
        if bt: s = np.sqrt(np.log(2)) / (2 * np.pi * bt) * OS; t = np.arange(-4 * OS, 4 * OS + 1); g = np.exp(-t**2 / (2 * s * s)); f = np.convolve(b, g / g.sum(), "same")
        z = np.exp(1j * np.pi / 2 * np.cumsum(f) / OS); w = widths(z, OS)
        r = [[500 / ww * bpsk_fade(10 ** (s / 10) * 6 * ww * 10 ** (-loss / 10)) for s in SN] for ww in (w[0], w[2])]
        print(f"{name:44} |  2 | {w[0]:.2f} {w[1]:.2f} {w[2]:.2f} |       -        ; " + " ".join(f"{v:4.0f}" for v in r[0]) + " ||       -        ; " + " ".join(f"{v:4.0f}" for v in r[1]), flush=True)
    fams = [(7, 7, "tone", "lin", None, 1), (7, 7, "link", "quintic", None, .3), (7, 7, "jump", "lin", None, 1), (7, 7, "jump", "lin", "par", 1),
            (7, 7, "link", "lin", None, 1), (7, 3.5, "link", "lin", None, 1), (7, 3.5, "link", "cubic", None, 1), (7, 3.5, "link", "quintic", None, 1),
            (7, 3.5, "link", "lin", "par", 1), (7, 3.5, "link", "cubic", "c1", 1), (7, 3.5, "link", "quintic", "c2", 1), (7, 7, "link", "cubic", "c1", 1), (7, 7, "link", "quintic", "c2", 1),
            (7, 2, "link", "cubic", None, 1), (7, 2, "link", "quintic", None, 1), (5, 2.5, "link", "cubic", "c1", 1), (5, 2.5, "link", "quintic", "c2", 1), (4, 2, "link", "cubic", "c1", 1), (8, 4, "link", "cubic", "c1", 1)]
    if len(sys.argv) > 1: fams = eval(sys.argv[1])
    for N, K, join, ik, bk, glide in fams:
        w = widths(stream(N, K, join, ik, bk, glide), OS)
        m = N if join == "tone" else (N * N if join == "jump" else N) * (N if bk else 1)
        r = [[[ceiling(N, K, join, ik, bk, glide, s, ww, c) for s in SN] for c in (0, 1)] for ww in (w[0], w[2])]
        name = f"N={N} K={K} {join} {ik}{' glide ' + str(glide) if glide < 1 else ''}{' +mid(' + bk + ')' if bk else ''}"
        print(f"{name:44} | {m:3} | {w[0]:.2f} {w[1]:.2f} {w[2]:.2f} | " + " ; ".join(" ".join(f"{v:4.0f}" for v in x) for x in r[0]) + " || " + " ; ".join(" ".join(f"{v:4.0f}" for v in x) for x in r[1]), flush=True)
