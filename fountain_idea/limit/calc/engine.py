"""Information rate of any signal built from a finite-state description, in white noise with a known channel, under the two limits
(peak envelope power 1; 500 Hz wide by the 26 dB rule). Everything is in units of the symbol: N samples a symbol.

A signal is: in symbol interval k,  x(t) = e^{j psi_k} e^{2 pi j theta_k / P} F[w_k](t),  w_k = the last K symbols (oldest first, base M),
theta_k = Kh * (sum of the symbols older than the window) mod P,  psi_k a known steady drift.  Constant-power continuous-phase signals
(any pulse, length, index h = Kh / P), the same through a short filter, and linear signals with memory all fit.

  whole : forward sum over every history (Arnold-Loeliger)          -> limit for any code
  symbol: one symbol at a time, the rest unknown                    -> a code over M-valued symbols, one pass
  bits  : one bit at a time (Gray), the rest unknown                -> a binary code, one pass
'tone' readings label the tone sent (u); 'phase' readings label the running sum v = sum(u) mod M, the phase reached (today's modem)."""
import numpy as np
import numba as nb
from math import gcd
from scipy.signal import welch, lfilter
from scipy.special import erf

N = 16
SNRS = (-18, -15, -12, -9, -6, -3, 0, 3, 6, 9, 12)


def shannon(snr): return 500 * np.log2(1 + 6 * 10 ** (np.asarray(snr) / 10))


def pulse(kind, L, n=N, bt=.3):
    """How much of a symbol's phase step is done, sample by sample over L symbols."""
    t = (np.arange(L * n) + .5) / n - L / 2
    if kind == "hs": g = np.cos(np.pi * t / L)
    elif kind == "rc": g = 1 + np.cos(2 * np.pi * t / L)
    elif kind == "rec": g = np.ones(L * n)
    elif kind == "gauss": k = 2 * np.pi * bt / np.sqrt(2 * np.log(2)); g = erf(k * (t + .5)) - erf(k * (t - .5))
    else: raise ValueError(kind)
    return np.cumsum(g / g.sum())


def cpm(u, M, h, q, n=N):
    """Tones u (0..M-1), rows = separate runs -> constant-power baseband; symbol k's glide starts at sample k * n."""
    u = np.atleast_2d(u); a = 2 * u - (M - 1); x = np.zeros((u.shape[0], (u.shape[1] + len(q) // n) * n)); x[:, :u.shape[1] * n:n] = a
    return np.exp(1j * np.pi * h * np.cumsum(lfilter(np.diff(np.r_[0, q]), 1, x, axis=1), axis=1))


def widths(s, fs=N, seg=2048):
    """26 dB width by power density, by total power, and the 99% width, in units of fs (limit/scratch/widths4.py, same rule as explore/compare.py:shape)."""
    fr, P = welch(s, fs, "hann", seg, return_onesided=False, detrend=False); cen = np.sum(fr * P) / P.sum(); o = np.argsort(abs(fr - cen)); f, p = abs(fr[o] - cen), P[o]
    c = np.cumsum(p); outside = np.maximum.accumulate(p[::-1])[::-1]; ok = np.flatnonzero(np.r_[outside[1:], 0] <= c / np.arange(1, len(p) + 1) * 10 ** -2.6)[0]
    return 2 * f[ok], 2 * f[np.searchsorted(c, (1 - 10 ** -2.6) * c[-1])], 2 * f[np.searchsorted(c, .99 * c[-1])]


def table(M, h, q, K, fir=None, n=N):
    """F[w]: the last interval of every window of K symbols, started from phase 0 (older symbols are whole turns of the state)."""
    W = M ** K; U = np.array(np.unravel_index(np.arange(W), (M,) * K)).T.reshape(W, K); s = cpm(U, M, h, q, n)[:, :K * n]
    if fir is not None: s = lfilter(fir, 1, s, axis=1)
    return s[:, (K - 1) * n:]


@nb.njit(cache=True, fastmath=True)
def _fb(y, nz, Fc, E2, sc, rot, M, K, u, vmap, post):
    n = y.shape[0]; W = Fc.shape[0]; ns = Fc.shape[1]; Mk1 = W // M; P = len(rot); S = P * Mk1; k0 = K - 1
    c = np.zeros(W, np.complex128); g = np.zeros((P, W)); A = np.zeros(S); B = np.zeros(S)
    m = 0
    for i in range(0, k0): m = m * M + u[i]
    th = 0; A[m] = 1.; dk = np.zeros(n); tk = np.zeros(n)
    keep = np.zeros((n if post else 1, S), np.float32); pu = np.zeros((n if post else 1, M)); pv = np.zeros((n if post else 1, M))
    for k in range(k0, n):
        top = -1e300
        for w in range(W):
            acc = 0j
            for j in range(ns): acc += Fc[w, j] * y[k, j]
            c[w] = acc
            for t in range(P):
                v = sc * (acc * rot[t]).real - E2[w]; g[t, w] = v
                if v > top: top = v
        if post:
            for s in range(S): keep[k, s] = A[s]
        B[:] = 0.; z = 0.
        for t in range(P):
            for mm in range(Mk1):
                a = A[t * Mk1 + mm]
                if a == 0.: continue
                for x in range(M):
                    w = mm * M + x; t2 = (t + w // Mk1) % P; val = a * np.exp(g[t, w] - top) / M; B[t2 * Mk1 + w % Mk1] += val; z += val
        w = m * M + u[k]; dk[k] = g[th, w] - np.log(z) - top; acc = 0j
        for j in range(ns): acc += Fc[w, j] * nz[k, j]
        tk[k] = sc * (acc * rot[th]).real; th = (th + w // Mk1) % P; m = w % Mk1      # tk: the noise's part of the true path's score, mean 0, used to steady the estimates
        for s in range(S): A[s] = B[s] / z
    if post:
        Bv = np.full(S, 1. / S); Bn = np.zeros(S)
        for k in range(n - 1, k0 - 1, -1):
            top = -1e300
            for w in range(W):
                acc = 0j
                for j in range(ns): acc += Fc[w, j] * y[k, j]
                for t in range(P):
                    v = sc * (acc * rot[t]).real - E2[w]; g[t, w] = v
                    if v > top: top = v
            Bn[:] = 0.; z = 0.
            for t in range(P):
                for mm in range(Mk1):
                    s = t * Mk1 + mm; a = keep[k, s]
                    for x in range(M):
                        w = mm * M + x; t2 = (t + w // Mk1) % P; s2 = t2 * Mk1 + w % Mk1; val = np.exp(g[t, w] - top) * Bv[s2]
                        Bn[s] += val; z += val; pu[k, x] += a * val; pv[k, vmap[s2]] += a * val
            for s in range(S): Bv[s] = Bn[s] / z
    return dk, tk, pu, pv


def gray_bits(M): v = np.arange(M); lab = v ^ v >> 1; b = M.bit_length() - 1; return (lab[:, None] >> np.arange(b - 1, -1, -1)) & 1


def steady(d, t, blk=40):
    """Mean of d with the known-mean-0 series t regressed out block by block (control variate), and its standard error."""
    m = len(d) // blk; D = d[:m * blk].reshape(m, blk).sum(1); T = t[:m * blk].reshape(m, blk).sum(1); b = np.cov(D, T)[0, 1] / T.var(ddof=1) if T.var() > 0 else 0.; r = D - b * T
    return r.mean() / blk, r.std(ddof=1) / np.sqrt(m) / blk


def _read(p, v, M, use, t):
    """(one symbol at a time, one bit at a time with Gray labels) from posteriors p of the symbols v."""
    p = p[use] / p[use].sum(1, keepdims=True); tr = v[use]; bit = gray_bits(M); sym = np.log2(M) + np.log2(p[np.arange(len(tr)), tr])
    bits = sum(1 + np.log2(np.where(bit[tr, j] == 1, p @ bit[:, j], p @ (1 - bit[:, j]))) for j in range(bit.shape[1])); return steady(sym, t[use])[0], steady(bits, t[use])[0]


def rates(F, P, M, K, Kh, h, s, u, Rs, snrs=SNRS, seed=0, post=True, n=N):
    """s: the sent samples at peak power 1, interval k = s[k*n:(k+1)*n]; Rs: symbols a second; SNR in 3 kHz against PEAK power.
    Returns rows (snr, whole, symbol by tone, bits by tone, symbol by phase, bits by phase, standard error of whole), bits a symbol."""
    ns = len(u); rng = np.random.default_rng(1000 + seed); noise = (rng.normal(size=ns * n) + 1j * rng.normal(size=ns * n)) / np.sqrt(2); k = np.arange(ns)
    turn = np.exp(1j * np.pi * h * (M - 1) * (k - K + 1))[:, None]; Fc = np.ascontiguousarray(F.conj()); e = (abs(F) ** 2).sum(1); Mk1 = M ** (K - 1); S = P * Mk1
    P2 = P * M // gcd(P, M) if post else P; S = P2 * Mk1; st = np.arange(S); rot = np.exp(-2j * np.pi * Kh * np.arange(P2) / P)      # the state counts the older symbols' sum mod P2
    dig = np.array(np.unravel_index(st % Mk1, (M,) * (K - 1))).sum(0) if K > 1 else 0; vmap = (st // Mk1 + dig) % M; ok = True
    v = np.cumsum(u) % M; use = np.arange(K + 3, ns - K - 4); out = []
    for snr in snrs:
        var = n * Rs / 3000 / 10 ** (snr / 10); nz = np.ascontiguousarray((noise * np.sqrt(var)).reshape(ns, n) * turn); y = np.ascontiguousarray(s[:ns * n].reshape(ns, n) * turn + nz)
        dk, tk, pu, pv = _fb(y, nz, Fc, e / var, 2 / var, rot, M, K, u.astype(np.int64), vmap.astype(np.int64), post); whole, se = steady(dk[K - 1:], tk[K - 1:])
        r = [snr, whole / np.log(2)] + ([*_read(pu, u, M, use, tk), *_read(pv, v, M, use, tk)] if post else [np.nan] * 4) + [se / np.log(2)]; out.append(r)
    return np.array(out)


def cpm_candidate(M, Kh, P, kind, L, bt=.3, fir=None, extra=0, nw=120000, seed=0):
    """Everything about one constant-power shape (optionally filtered): widths in symbol rates, peak over mean, and what `rates` needs."""
    h = Kh / P; q = pulse(kind, L, bt=bt); rng = np.random.default_rng(seed); u = rng.integers(0, M, nw); s = cpm(u, M, h, q)[0]
    if fir is not None: s = lfilter(fir, 1, s)
    peak = (abs(s[200 * N:-200 * N]) ** 2).max(); mean = np.mean(abs(s[200 * N:-200 * N]) ** 2); wd, wt, w99 = widths(s[200 * N:-200 * N]); K = L + extra
    return dict(M=M, Kh=Kh, P=P, h=h, K=K, q=q, fir=fir, scale=1 / np.sqrt(peak), papr=10 * np.log10(peak / mean), wd=wd, wt=wt, w99=w99, u=u, s=s)


def cpm_rates(c, Rs=None, nsym=8000, snrs=SNRS, post=True, seed=0):
    Rs = Rs or 500 / max(c["wd"], c["wt"]); F = table(c["M"], c["h"], c["q"], c["K"], c["fir"]) * c["scale"]
    return Rs, rates(F, c["P"], c["M"], c["K"], c["Kh"], c["h"], c["s"][:(nsym + 8) * N] * c["scale"], c["u"][:nsym], Rs, snrs, seed, post)
