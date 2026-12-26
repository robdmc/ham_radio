"""Phase built from powers of time. Discrete model: N cells per symbol, sample n has phase 2*pi*f(n)/N, f a polynomial mod prime N.
Ceilings (mutual information, ideal outer code) with fading constant over a symbol; rate allows one extra tone width of spill."""
import numpy as np, itertools, sys
from scipy.special import ive
rng = np.random.default_rng(5); B = 500.0
def family(N, order, slopes=None):
    n = np.arange(N); sl = range(N) if slopes is None else slopes
    co = [range(N)] + ([sl] if order >= 2 else []) + ([range(N)] if order >= 3 else [])
    return np.array([np.exp(2j * np.pi * ((c[0] * n + (c[1] * n * n if order >= 2 else 0) + (c[2] * n ** 3 if order >= 3 else 0)) % N) / N) for c in itertools.product(*co)])
def mi(X, rho, fade, coherent, phases=1, S=6000, chunk=1000):
    M, N = X.shape; tot = 0.0
    for _ in range(S // chunk):
        m = rng.integers(0, M, chunk); g = np.sqrt(rng.exponential(1, chunk)) if fade else np.ones(chunk)
        y = np.sqrt(rho) * g[:, None] * X[m] + (rng.normal(0, np.sqrt(.5), (chunk, N)) + 1j * rng.normal(0, np.sqrt(.5), (chunk, N)))
        z = y @ X.conj().T; a = 2 * np.sqrt(rho) * g[:, None]
        if coherent:
            met = np.concatenate([a * (z * p).real for p in (1, -1j, -1, 1j)[:phases]], 1)
        else:
            v = a * abs(z); met = np.log(ive(0, v)) + v
        d = met - met[np.arange(chunk), m][:, None]; mx = d.max(1)
        tot += np.sum(mx + np.log(np.exp(d - mx[:, None]).sum(1))) / np.log(2)
    return np.log2(M * (phases if coherent else 1)) - tot / S
if __name__ == "__main__":
    for N in (7, 13):
        for o in (2, 3):
            X = family(N, o); G = abs(X @ X.conj().T) / N; print(f"N={N} order {o}: {len(X)} symbols, correlations seen {sorted(set(np.round(G[0, 1:], 3)))[:6]}, 1/sqrt(N)={N**-.5:.3f}")
    cases = [("tones N=8* energy", None)] + [(f"N={N} o{o} {'coh' if c else 'energy'}{' x4ph' if p > 1 else ''}{' halfslopes' if h else ''}", (N, o, c, p, h))
             for N, o, c, p, h in ((7, 1, 0, 1, 0), (7, 2, 0, 1, 0), (7, 2, 1, 4, 0), (7, 3, 0, 1, 0), (13, 1, 0, 1, 0), (13, 2, 0, 1, 0), (13, 2, 0, 1, 1), (13, 2, 1, 4, 0), (13, 3, 0, 1, 0), (17, 2, 0, 1, 0), (31, 2, 0, 1, 0))]
    print("bit/s in 500 Hz, fading | bits per symbol at -6 dB"); print(f"{'case':34}" + "".join(f"{s:>6}" for s in (-9, -6, -3, 0, 3)))
    for name, c in cases[1:]:
        N, o, coh, ph, half = c; X = family(N, o, [x % N for x in range(-(N // 4), N // 4 + 1)] if half else None); r = []
        for s in (-9, -6, -3, 0, 3): r.append(mi(X, 10 ** (s / 10) * 6, 1, coh, ph, S=3000 if len(X) > 500 else 6000))
        print(f"{name:34}" + "".join(f"{B / (N + 1) * v:>6.0f}" for v in r) + f"   | {r[1]:.2f} of {np.log2(len(X) * (ph if coh else 1)):.2f}", flush=True)
