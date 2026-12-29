"""Round 5: the fitted path not taken as a fact inside the search. The search carries a small extra state for the RESIDUAL error of the fit, one common complex
factor on the whole fitted path (a few phases x a few sizes), wandering slowly from symbol to symbol, summed over in the forward-backward pass.
search_r is fsnap/stream.py `search` with that state; grid() builds the levels, their stationary weights and the moves allowed. Go / no-go test: residtest.py."""
import os, sys
import numba as nb, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
for p in (HERE, os.path.join(os.path.dirname(os.path.dirname(HERE)), "explore")):
    if p not in sys.path: sys.path.insert(0, p)
from fsnap.stream import EDGE


def grid(phases=12, sizes=(.6, 1., 1.5), spread=.5, move=.02, step=None):
    """Levels rho of the residual factor; pi: how likely each is in the long run (centred on 1, mean square distance `spread`); nbr, tw: each level's moves (itself, the
    phase either side, the size either side) and their chances per symbol: a neighbour is proposed with chance `move` and taken as far as it is no less likely."""
    S = len(sizes); ang = 2 * np.pi * np.arange(phases) / phases if step is None else (np.arange(phases) - (phases - 1) / 2) * np.deg2rad(step)      # step (degrees): levels either side of 0 only, no wrap
    rho = np.array([s * np.exp(1j * a) for s in sizes for a in ang]); pi = np.exp(-abs(rho - 1) ** 2 / spread); pi /= pi.sum(); Q = len(rho)
    nbr = np.zeros((Q, 5), np.int64); tw = np.zeros((Q, 5))
    for q in range(Q):
        s, a = divmod(q, phases); up, dn = ((a + 1) % phases, (a - 1) % phases) if step is None else (min(a + 1, phases - 1), max(a - 1, 0))
        cand = [s * phases + up, s * phases + dn, (s + 1) * phases + a if s + 1 < S else q, (s - 1) * phases + a if s > 0 else q]
        nbr[q, 0] = q
        for j, t in enumerate(cand): nbr[q, j + 1] = t; tw[q, j + 1] = 0. if t == q else move * min(1., pi[t] / pi[q])
        tw[q, 0] = 1 - tw[q, 1:].sum()
    return rho, pi, nbr, tw


@nb.njit(cache=True, fastmath=True)
def search_r(y, H, w, X, prior, old, new, spr, d0, rho, pi, nbr, tw):
    """`search` with a residual state. Returns the probabilities of each symbol's phase (its own prior left out) and the mean residual factor at each symbol."""
    n, M = prior.shape; K = X.shape[0]; D = H.shape[1]; Q = len(rho); J = nbr.shape[1]; c = np.zeros((n, K), np.complex128); e = np.zeros((n, K))
    for k in range(n):
        for j in range(spr):
            m = k * spr + j
            if m >= len(y): continue
            for i in range(K):
                s = 0j
                for d in range(D): s += H[m, d] * X[i, j - d - d0 + EDGE]
                c[k, i] += w[m] * y[m] * s.conjugate(); e[k, i] += w[m] * (s.real ** 2 + s.imag ** 2)
    rot = np.exp(-2j * np.pi * np.arange(M) / M); r2 = np.abs(rho) ** 2; rc = np.conj(rho); A = np.zeros((n + 1, K, Q)); Bm = np.zeros((K, Q)); top = np.zeros(n)
    for t in range(K):
        for q in range(Q): A[0, t, q] = pi[q] / K
    for k in range(n):
        mx = -1e300
        for r in range(M):
            for i in range(K):
                cr = c[k, i] * rot[r]
                for q in range(Q):
                    g = 2 * (rc[q] * cr).real - r2[q] * e[k, i]
                    if g > mx: mx = g
        top[k] = mx; Bm[:] = 0.
        for t in range(K):
            for q in range(Q):
                a = A[k, t, q]
                for j in range(J): Bm[t, nbr[q, j]] += a * tw[q, j]
        z = 0.
        for r in range(M):
            for i in range(K):
                t0 = old[r, i]; t1 = new[r, i]; p = prior[k, t1 % M]; cr = c[k, i] * rot[r]
                if p <= 0.: continue
                for q in range(Q):
                    g = 2 * (rc[q] * cr).real - r2[q] * e[k, i] - mx
                    if g > -70.: v = Bm[t0, q] * np.exp(g) * p; A[k + 1, t1, q] += v; z += v
        z = 1. / (z + 1e-300)
        for t in range(K):
            for q in range(Q): A[k + 1, t, q] = A[k + 1, t, q] * z + 1e-30
    Bk = np.full((K, Q), 1. / (K * Q)); C = np.zeros((K, Q)); out = np.zeros((n, M)); res = np.zeros(n, np.complex128); wq = np.zeros(Q)
    for k in range(n - 1, -1, -1):
        Bm[:] = 0.; C[:] = 0.; mx = top[k]; wq[:] = 0.
        for t in range(K):
            for q in range(Q):
                a = A[k, t, q]
                for j in range(J): Bm[t, nbr[q, j]] += a * tw[q, j]
        for r in range(M):
            for i in range(K):
                t0 = old[r, i]; t1 = new[r, i]; p = prior[k, t1 % M]; cr = c[k, i] * rot[r]
                for q in range(Q):
                    g = 2 * (rc[q] * cr).real - r2[q] * e[k, i] - mx
                    if g > -70.: v = np.exp(g) * Bk[t1, q]; out[k, t1 % M] += Bm[t0, q] * v; C[t0, q] += v * p; wq[q] += Bm[t0, q] * v * p
        out[k] /= out[k].sum() + 1e-300; sq = wq.sum() + 1e-300
        for q in range(Q): res[k] += rho[q] * wq[q] / sq
        z = 0.
        for t in range(K):
            for q in range(Q):
                v = 0.
                for j in range(J): v += tw[q, j] * C[t, nbr[q, j]]
                Bk[t, q] = v; z += v
        z = 1. / (z + 1e-300)
        for t in range(K):
            for q in range(Q): Bk[t, q] = Bk[t, q] * z + 1e-30
    return out, res
