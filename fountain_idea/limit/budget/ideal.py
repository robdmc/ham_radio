"""ideal.py TRIALS: what the 8hs2 signal carries on the bench's own paths (seed0 2000), path known, ideal code. No receiver.
Forward recursion over the receiver's 64 states with the true five-copy path; noise white at 800 Hz. Random symbols. Per path: information
gathered against airtime, (a) every symbol unknown, (b) the modem's known symbols known, (c) as b, read one bit at a time in one pass (Gray).
Reports bit/s averaged over a long stretch (ergodic) and 1024 / mean airtime to reach 1024 bits (one message)."""
import json, sys
from concurrent.futures import ProcessPoolExecutor
import numba as nb
from common import *


@nb.njit(cache=True, fastmath=True)
def gather(y, H, w, X, prior, old, new, spr, d0, v, L):
    n, M = prior.shape; K = X.shape[0]; D = H.shape[1]; A = np.full(K, 1. / K); B = np.zeros(K); out = np.zeros(n); E = 4; c = np.zeros(K, np.complex128); e = np.zeros(K); rot = np.exp(-2j * np.pi * np.arange(M) / M); g = np.zeros((M, K))
    for k in range(n):
        c[:] = 0; e[:] = 0; top = -1e300
        for j in range(spr):
            m = k * spr + j
            for i in range(K):
                s = 0j
                for d in range(D): s += H[m, d] * X[i, j - d - d0 + E]
                c[i] += w * y[m] * s.conjugate(); e[i] += w * (s.real ** 2 + s.imag ** 2)
        for r in range(M):
            for i in range(K): g[r, i] = 2 * (c[i] * rot[r]).real - e[i]; top = max(top, g[r, i])
        B[:] = 0; vo = 0; vn = 0
        for j in range(L): vo = vo * M + (v[k - L + j] if k - L + j >= 0 else 0); vn = vn * M + (v[k - L + 1 + j] if k - L + 1 + j >= 0 else 0)
        true = 0.
        for r in range(M):
            for i in range(K):
                t = new[r, i]; B[t] += A[old[r, i]] * np.exp(g[r, i] - top) * prior[k, t % M]
                if old[r, i] == vo and t == vn: true = g[r, i]
        z = B.sum(); out[k] = true - top - np.log(z); A[:] = B / z
    return out / np.log(2)


SECS = {-12.: 38., -6.: 25., 0.: 20.}
m = None


def one(job):
    global m
    ch, snr, seed = job; m = m or Oracle(tuned=True); body, c, e, lim, d, Ht = make(ch, snr, seed, m); m.tell(body, c, 1.); n = int(SECS[snr] * m.rate); y = m.clean[:int((.25 + SECS[snr] + .06) * FS) - 120]; m.y_len = len(y); m.tune(y, n); m.H0 = None; z = m.cut(y, n, m.tun)
    assert len(z) >= n * m.spr; H = m.path0(z); miss = m.miss.mean() / np.mean(abs(m.z0) ** 2); rng = np.random.default_rng([seed, 9]); v = rng.integers(0, 8, n); S = copies(np.eye(8)[v], m, len(z)); var = 800 / 3000 / 10 ** (snr / 10); y = np.sum(H * S, 1) + rng.normal(size=(len(z), 2)) @ [1, 1j] * np.sqrt(var / 2)
    X = table(m.kind); kn = m.known[:n]; flat = np.full((n, 8), 1 / 8); pr = np.where(kn[:, None], np.eye(8)[v], 1 / 8); a = (y, H.copy(), 1 / var, X); b = (*maps(8, 2), m.spr, TAPS[0], v, 2)
    whole = np.cumsum(gather(*a, flat, *b)); paid = np.cumsum(gather(*a, pr, *b)); Q = search(y, H.copy(), np.full(len(y), 1 / var), X, pr, *maps(8, 2), m.spr, TAPS[0]); l = m.bits(Q, np.full_like(pr, 1 / 8)); sg = 1 - 2 * m.bit[v]; bits = np.cumsum(np.where(kn, 0, (1 - np.logaddexp(0, -l * sg) / np.log(2)).sum(1)))
    t = np.arange(1, n + 1) / m.rate; hit = lambda I: float(np.interp(1024, np.maximum.accumulate(I), t)) if I.max() > 1024 else float(1024 / I[-1] * t[-1])
    sh = np.mean(500 * np.log2(1 + 6 * 10 ** (snr / 10) * bench.gain(d, Ht[:int(SECS[snr] * 50)])))
    return dict(channel=ch, snr=snr, seed=seed, miss=float(miss), secs=float(t[-1]), rate=[float(sh)] + [float(I[-1] / t[-1]) for I in (whole, paid, bits)], air=[float(lim)] + [hit(I) for I in (whole, paid, bits)])


if __name__ == "__main__":
    n = int(sys.argv[1]); out = open("ideal.jsonl", "a")
    with ProcessPoolExecutor(1) as pool:
        for s in (-12., -6., 0.):
            for ch in ("awgn", "measured", "moderate", "disturbed"):
                T = list(pool.map(one, [(ch, s, 2000 + i) for i in range(n)])); [out.write(json.dumps(t) + "\n") for t in T]; out.flush(); r = np.mean([t["rate"] for t in T], 0); a = 1024 / np.mean([t["air"] for t in T], 0)
                print(f"{ch:9} {s:4.0f} ergodic {bench.ergodic(ch, s):4.0f} | long-run shannon/whole/paid/bitwise " + " ".join(f"{v:4.0f}" for v in r) + " | one message " + " ".join(f"{v:4.0f}" for v in a) + f" | path outside five copies {np.mean([t['miss'] for t in T]):.4f} (max {max(t['miss'] for t in T):.4f})", flush=True)
