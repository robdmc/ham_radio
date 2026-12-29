"""Model for the iterate track: the 8-phase gliding signal on a known steady channel in white noise, read by a forward-backward pass that takes
priors on the bits and returns what the signal adds (extrinsic). Two ways of putting bits on the signal:
  diff=False : a symbol names an absolute phase (today's modem). Memory is finite, so even with every other bit known a bit stays uncertain.
  diff=True  : a symbol names the phase STEP (the tone). The signal is then a recursive code: with every other bit known, a bit is certain.
SNR is signal power over noise power in 3 kHz. No known symbols except the very first.
"""
from functools import lru_cache
import numpy as np, numba as nb

H1, H2, H3 = .3073, .8935, 1.1064


def J(s): return (1 - 2 ** (-H1 * np.asarray(s, float) ** (2 * H2))) ** H3            # information in a consistent Gaussian soft bit of spread s


def Jinv(I): I = np.clip(I, 1e-9, 1 - 1e-9); return (-np.log2(1 - I ** (1 / H3)) / H1) ** (1 / (2 * H2))


def glide(sps, L=2):
    t = (np.arange(L * sps) + .5) / sps - L / 2; g = np.where(abs(t) < 1, np.cos(np.pi * t / 2), 0); return np.cumsum(g / g.sum())


LABELS = {"gray": [0, 1, 3, 2, 6, 7, 5, 4], "natural": [0, 1, 2, 3, 4, 5, 6, 7], "anti": [0, 3, 5, 6, 1, 2, 4, 7], "ssp": [0, 5, 2, 7, 4, 1, 6, 3], "msp": [0, 1, 2, 7, 4, 5, 6, 3]}


def bitmap(label, M=8):
    """value x bit: the bits (first = most significant) that name each symbol value; and place: label -> value."""
    lab = np.array(LABELS[label]) if isinstance(label, str) else np.asarray(label); b = M.bit_length() - 1
    return ((lab[:, None] >> np.arange(b - 1, -1, -1)) & 1).astype(np.int64), np.argsort(lab)


@lru_cache
def _tab(M, sps):
    Q = glide(sps); p = np.arange(M)
    X0 = np.exp(1j * np.pi / M * ((2 * p[:, None, None] - (M - 1)) * Q[None, None, sps:] + (2 * p[None, :, None] - (M - 1)) * Q[None, None, :sps]))
    v0, v1, v2 = np.meshgrid(p, p, p, indexing="ij"); return Q, X0.conj().reshape(M * M, sps).T.copy(), (v1 - v0) % M, (v2 - v1) % M, np.exp(-2j * np.pi * p / M)[v0]


def wave(v, M=8, sps=30):
    n = len(v); Q = _tab(M, sps)[0]; a = 2 * ((v - np.r_[0, v[:-1]]) % M) - (M - 1); x = np.zeros((n + 1) * sps); x[:n * sps:sps] = a
    return np.exp(1j * np.pi / M * np.cumsum(np.convolve(x, np.diff(np.r_[0, Q]))[:len(x)]))[:n * sps]


def hear(v, snr3k, rng, M=8, sps=30):
    """Absolute phases v -> E[k, two back, one back, this]: likelihood weight of each history in interval k (scaled per k), and the log scale."""
    n = len(v); Q, Xc, d1, d2, rot = _tab(M, sps); s = wave(v, M, sps); esn0 = 10 ** (snr3k / 10) * 3000 / (8000 / sps); var = sps / esn0
    y = s + (rng.normal(size=len(s)) + 1j * rng.normal(size=len(s))) * np.sqrt(var / 2)
    y = y.reshape(n, sps) * np.exp(1j * np.pi * (M - 1) / M * (np.arange(n) - 1))[:, None]; c = (y @ Xc).reshape(n, M, M) * (2 / var)
    G = (c[:, d1, d2] * rot[None]).real; top = G.reshape(n, -1).max(1); return np.exp(G - top[:, None, None, None]), G


@nb.njit(cache=True, fastmath=True)
def bcjr(E, pr, diff, v0):
    """E: n x M x M x M; pr: n x M priors on each symbol's value (phase, or step if diff); v0: the first phase (known).
    Returns n x M: what the signal says of each symbol's value, its own prior left out; and state marginals of the phase n x M."""
    n, M = pr.shape; A = np.zeros((n, M, M)); A[0, 0, v0] = 1.; out = np.zeros((n, M)); ph = np.zeros((n, M)); ph[0, v0] = 1.
    for i in range(1, n):
        z = 0.
        for a in range(M):
            for b in range(M):
                w = A[i - 1, a, b]
                if w < 1e-200: continue
                for c in range(M):
                    s = (c - b) % M if diff else c; t = w * E[i, a, b, c] * pr[i, s]; A[i, b, c] += t; z += t
        z = 1. / (z + 1e-300)
        for b in range(M):
            for c in range(M): A[i, b, c] *= z
    Bk = np.full((M, M), 1. / (M * M)); C = np.zeros((M, M))
    for i in range(n - 1, 0, -1):
        C[:] = 0.; z = 0.; zo = 0.
        for a in range(M):
            for b in range(M):
                w = A[i - 1, a, b]
                for c in range(M):
                    g = E[i, a, b, c] * Bk[b, c]; s = (c - b) % M if diff else c; o = w * g; out[i, s] += o; zo += o; ph[i, c] += o * pr[i, s]; t = g * pr[i, s]; C[a, b] += t; z += t
        zo = 1. / (zo + 1e-300); z = 1. / (z + 1e-300); zp = 1e-300
        for s in range(M): out[i, s] = out[i, s] * zo + 1e-30; zp += ph[i, s]
        for s in range(M): ph[i, s] /= zp
        for a in range(M):
            for b in range(M): Bk[a, b] = C[a, b] * z + 1e-200
    out[0] = 1. / M
    return out, ph


@nb.njit(cache=True, fastmath=True)
def to_bits(ext, la, bm):
    """Symbol extrinsics + prior soft bits (log odds of 0) -> extrinsic soft bits; the other bits of the same symbol help."""
    n, M = ext.shape; b = la.shape[1]; out = np.zeros((n, b)); p0 = 1. / (1. + np.exp(-la))
    for i in range(n):
        for j in range(b):
            num = 1e-300; den = 1e-300
            for s in range(M):
                w = ext[i, s]
                for q in range(b):
                    if q != j: w *= p0[i, q] if bm[s, q] == 0 else 1. - p0[i, q]
                if bm[s, j] == 0: num += w
                else: den += w
            out[i, j] = np.log(num / den)
    return out


def to_syms(la, bm):
    p0 = 1 / (1 + np.exp(-np.clip(la, -40, 40))); return np.prod(np.where(bm[None] == 0, p0[:, None, :], 1 - p0[:, None, :]), 2)


def info(l, bits): return 1 - np.mean(np.log2(1 + np.exp(-np.clip((1 - 2 * bits) * l, -50, 50))))


def phases(bits, bm_place, diff, M=8):
    """n x b bits -> absolute phases."""
    bm, place = bm_place; b = bits.shape[1]; s = place[bits @ (1 << np.arange(b - 1, -1, -1))]; return np.cumsum(s) % M if diff else s


def transfer(snr, label, diff, IA, n=20000, seed=0, bec=False, M=8, sps=30):
    """The search's transfer curve: information about the bits fed in as priors -> information coming out, per bit."""
    rng = np.random.default_rng(seed); b = M.bit_length() - 1; bm, place = bitmap(label, M); bits = rng.integers(0, 2, (n, b)); v = phases(bits, (bm, place), diff, M); E, _ = hear(v, snr, rng, M, sps); out = []
    for ia in IA:
        if bec: la = np.where(rng.random((n, b)) < ia, (1 - 2 * bits) * 40., 0.)
        elif ia <= 0: la = np.zeros((n, b))
        elif ia >= 1: la = (1 - 2 * bits) * 40.
        else: s = Jinv(ia); la = (1 - 2 * bits) * (s * s / 2) + s * rng.normal(size=(n, b))
        ext, _ = bcjr(E, to_syms(la, bm), diff, v[0]); le = to_bits(ext, la, bm); out.append(info(le[5:-5], bits[5:-5]))
    return np.array(out)


def whole(snr, n=20000, seed=0, M=8, sps=30):
    """Bits per symbol the signal carries as a whole (uniform symbols)."""
    rng = np.random.default_rng(seed); v = rng.integers(0, M, n); E, G = hear(v, snr, rng, M, sps); A = np.zeros((M, M)); A[0, v[0]] = 1; tot = 0.
    for i in range(1, n): t = np.einsum("ab,abc->bc", A, E[i]) / M; z = t.sum(); A = t / z; tot += np.log(z)
    true = np.log(E[np.arange(1, n), np.r_[0, v[:-2]], v[:-2 + 1], v[1:]]).sum(); return (true - tot) / (n - 1) / np.log(2)
