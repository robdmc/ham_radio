# /// script
# requires-python = ">=3.11"
# dependencies = ["numpy", "numba"]
# ///
"""True ceilings of constant-power signals, memory included (the information rate of a finite-state signal, Arnold and Loeliger's method).

  uv run explore/ceilings/memory.py [--check] [M,p/q,pulse ...]

Every signal here is: M tones p/q of a symbol rate apart, the frequency gliding between them by a pulse shape. Paths that link
tones are the same thing with a triangular pulse ("tri"); GMSK is 2,1/2,g.3. Pulses: rect, g<BT>, tri, quad (parabola through
three tones), rc<L> (raised cosine over L symbols), hs<L> (half sine). Phase known, independent equally likely symbols.
The symbol rate is set so the 26 dB density width, or the 99% power width, is 500 Hz. Fading: one strength per long stretch, averaged."""
import sys
from concurrent.futures import ProcessPoolExecutor
import numba as nb, numpy as np

OS = 8; DB = np.arange(-12, 27, 3.); SN = (-6, -3, 0, 3, 6, 10)


def pulse(name):
    """Frequency pulse, area 1, OS steps per symbol, a whole number of symbols long."""
    t = lambda L: (np.arange(L * OS) + .5) / OS - L / 2
    if name == "rect": g = np.ones(OS)
    elif name == "tri": g = 1 - abs(t(2))
    elif name == "quad": x = abs(t(3)); g = np.where(x < .5, .75 - x ** 2, (1.5 - x) ** 2 / 2)
    elif name[0] == "g":
        bt = float(name[1:]); L = 2 if bt >= .5 else 3 if bt >= .28 else 4 if bt >= .2 else 5; s = np.sqrt(np.log(2)) / (2 * np.pi * bt); f = np.arange(-4 * OS, 4 * OS + 1) / OS
        k = np.exp(-f ** 2 / 2 / s ** 2); u = np.convolve(np.repeat(np.eye(9)[4], OS), k / k.sum(), "same"); c = len(u) // 2; g = u[c - L * OS // 2:c + (L * OS + 1) // 2]
    elif name[:2] == "rc": L = int(name[2:]); g = 1 + np.cos(2 * np.pi * t(L) / L)
    else: L = int(name[2:]); g = np.cos(np.pi * t(L) / L)
    return g / g.sum()


def signal(M, h, g, n, rng):
    u = rng.integers(0, M, n); x = np.zeros(n * OS); x[::OS] = 2 * u - (M - 1); return u, np.exp(1j * np.pi * h * np.cumsum(np.convolve(x, g)[:n * OS]))


def widths(M, h, g, n=60000):
    """(99% power, 26 dB below the inside's mean density), in symbol rates."""
    z = signal(M, h, g, n, np.random.default_rng(1))[1]; N = 64 * OS; w = np.hanning(N); P = sum(abs(np.fft.fft(z[i:i + N] * w)) ** 2 for i in range(0, len(z) - N, N // 2)); f = np.fft.fftfreq(N, 1 / OS)
    P = (P + P[-np.arange(N)]) / 2; o = np.argsort(abs(f)); a, p = abs(f[o]), P[o]; c = np.cumsum(p); out = np.r_[np.maximum.accumulate(p[::-1])[::-1][1:], 0]
    return 2 * a[np.searchsorted(c, .99 * c[-1])], 2 * a[np.flatnonzero(out <= c / np.arange(1, N + 1) * 10 ** -2.6)[0]]


@nb.njit(cache=True, fastmath=True)
def forward(y, W, turn, M, q, p, es):
    """log2 likelihood of y, all symbol sequences equally likely, per symbol. W[pattern]: waveform given the last L symbols; state: phase step x last L-1 symbols."""
    n = len(y); K, os = W.shape; Q = K // M; A = np.zeros((q, Q)); C = np.zeros((q, K), np.complex128); tot = 0.; B = np.zeros((q, Q)); amp = 2 * np.sqrt(es / os)
    rot = np.exp(-2j * np.pi * np.arange(q) / q); A[:] = 1 / (q * Q)
    for i in range(n):
        B[:] = 0; top = -1e300
        for k in range(K):
            c = 0j
            for j in range(os): c += y[i, j] * W[k, j].conjugate()
            for s in range(q): C[s, k] = c * rot[s]
        for s in range(q):
            for k in range(K): top = max(top, C[s, k].real)
        for s in range(q):
            for k in range(K):                              # k = oldest ... newest, base M; the oldest symbol leaves and turns the phase for good
                old = k // Q; B[(s + p * old) % q, k % Q if Q > 1 else 0] += A[s, k // M] / M * np.exp(amp * (C[s, k].real - top)) if Q > 1 else 0
                if Q == 1: B[(s + p * k) % q, 0] += A[s, 0] / M * np.exp(amp * (C[s, k].real - top))
        z = B.sum(); A[:] = B / z; tot += np.log(z) + amp * top
    return tot / n / np.log(2)


def curve(M, p, q, g, n=12000, seed=2):
    """Bits per symbol at each symbol energy over noise density in DB, steady signal."""
    L = len(g) // OS; h = p / q; ph = np.cumsum(g); K = M ** L; pat = np.array(np.unravel_index(np.arange(K), (M,) * L)).T      # oldest first
    F = np.array([ph[(L - 1 - j) * OS:(L - j) * OS] for j in range(L)]); W = np.exp(1j * np.pi * h * ((2 * pat - (M - 1)) @ F))
    rng = np.random.default_rng(seed); u, z = signal(M, h, g, n, rng); z = z.reshape(n, OS)
    # the known part of the turning: symbols that have left contribute pi h (2u - M + 1) each; keep 2 pi h u in the state, undo the rest
    z = z * np.exp(1j * np.pi * h * (M - 1) * np.maximum(np.arange(n) - L + 1, 0))[:, None]; w = (rng.normal(size=z.shape) + 1j * rng.normal(size=z.shape)) * np.sqrt(.5); out = []
    for db in DB:
        es = 10 ** (db / 10); y = np.sqrt(es / OS) * z + w; ll = forward(y, W, h, M, q, p, es)
        same = np.mean(2 * np.sqrt(es / OS) * np.sum((y * z.conj()).real, 1)) / np.log(2); out.append(max(0., same - ll))
    return np.array(out)


FADE = -np.log((np.arange(400) + .5) / 400)


def rates(c, sym, fade=True):
    """bit/s at the SNRs in SN for a symbol rate sym."""
    out = []
    for s in SN: e = 10 ** (s / 10) * 3000 / sym * (FADE if fade else np.ones(1)); d = 10 * np.log10(e); out.append(sym * np.mean(np.where(d < DB[0], c[0] * e / 10 ** (DB[0] / 10), np.interp(d, DB, c))))
    return out


def one(spec):
    M, h, name = spec.split(","); M = int(M); p, q = map(int, h.split("/")); g = pulse(name); w = widths(M, p / q, g); c = curve(M, p, q, g); return spec, w, rates(c, 500 / w[1]), rates(c, 500 / w[0]), c


def main():
    a = sys.argv[1:]
    if "--check" in a:
        r = np.random.default_rng(0).normal(size=400000); print("MSK in steady noise should match plus/minus-one signalling: dB, calculated, exact")
        c = curve(2, 1, 2, pulse("rect"), 40000)
        for d, v in zip(DB, c): e = 10 ** (d / 10); print(f"{d:5.0f} {v:.3f} {1 - np.mean(np.logaddexp(0, -4 * np.sqrt(e) * (np.sqrt(e) + r * np.sqrt(.5)))) / np.log(2):.3f}")
        return
    J = [x for x in a if "," in x] or DEFAULT
    with ProcessPoolExecutor(7) as pool: R = list(pool.map(one, J))
    print(f"{'signal':16} widths 99% 26dB | bit/s, fading, 26 dB width = 500 Hz, at {SN} dB | same, 99% width = 500 Hz")
    for spec, w, r26, r99, _ in sorted(R, key=lambda r: -r[2][2]): print(f"{spec:16} {w[0]:5.2f} {w[1]:5.2f} | " + " ".join(f"{v:4.0f}" for v in r26) + " | " + " ".join(f"{v:4.0f}" for v in r99))


DEFAULT = ["2,1/2,rect", "2,1/2,g.5", "2,1/2,g.3", "2,1/2,g.2", "2,1/2,tri", "2,1/2,quad", "2,1/3,g.3", "2,2/3,g.3", "4,1/4,g.3", "4,1/3,g.3", "4,1/5,g.3", "4,1/2,g.3", "4,1/4,tri", "4,1/4,quad", "4,1/3,quad", "4,1/5,tri", "8,1/8,tri", "8,1/6,tri", "8,1/10,tri", "4,1/4,rect", "4,1/6,g.3", "7,1/7,tri"]
if __name__ == "__main__": main()
