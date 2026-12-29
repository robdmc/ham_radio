import numpy as np
from scipy.signal import welch
from bicm import glide
FS = 8000
def widths(M, sps, n=300000, seg=4096, only=None):
    rng = np.random.default_rng(0); v = rng.integers(0, M, n)
    if only is not None: v = only[rng.integers(0, len(only), n)]
    Q = glide(sps); a = 2 * ((v - np.r_[0, v[:-1]]) % M) - (M - 1); x = np.zeros((n + 1) * sps); x[:n * sps:sps] = a
    s = np.exp(1j * np.pi / M * np.cumsum(np.convolve(x, np.diff(np.r_[0, Q]))[:len(x)]))
    fr, P = welch(s, FS, "hann", seg, return_onesided=False, detrend=False); cen = np.sum(fr * P) / P.sum(); o = np.argsort(abs(fr - cen)); f, p = abs(fr[o] - cen), P[o]
    c = np.cumsum(p); outside = np.maximum.accumulate(p[::-1])[::-1]; ok = np.flatnonzero(np.r_[outside[1:], 0] <= c / np.arange(1, len(p) + 1) * 10 ** -2.6)[0]
    return 2 * f[ok], 2 * f[np.searchsorted(c, (1 - 10 ** -2.6) * c[-1])], 2 * f[np.searchsorted(c, .99 * c[-1])], 10 * np.log10(p[f > 250].sum() / p.sum()), p.sum() ** 2 / (p ** 2).sum() * FS / seg, cen
print(f"{'signal':34}{'sym/s':>7}{'26dB dens':>10}{'26dB tot':>9}{'99%':>6}{'>250 dB':>8}{'eff':>6}{'centre':>8}")
for name, M, sps, only in (("8 phases", 8, 30, None), ("4 phases", 4, 24, None), ("4 phases", 4, 25, None), ("4 phases", 4, 26, None), ("4 phases", 4, 30, None), ("4 of the 8 phases (even ones)", 8, 30, np.array([0, 2, 4, 6]))):
    w = widths(M, sps, only=only); print(f"{name:34}{FS / sps:7.0f}{w[0]:10.0f}{w[1]:9.0f}{w[2]:6.0f}{w[3]:8.1f}{w[4]:6.0f}{w[5]:8.1f}", flush=True)
