"""Fair comparison: slow each rule's clock until its width equals today's, then compare bits a second at the same SNR."""
import sys
import numpy as np
from scipy.signal import welch
from wrap import FS, SPS, M, wave, greedy
from wraprate import rule, rate


def widths(a, seg=4096):
    s = wave(a); fr, P = welch(s, FS, "hann", seg, return_onesided=False, detrend=False); o = np.argsort(abs(fr)); f, p = abs(fr[o]), P[o]
    c = np.cumsum(p); outside = np.maximum.accumulate(p[::-1])[::-1]; ok = np.flatnonzero(np.r_[outside[1:], 0] <= c / np.arange(1, len(p) + 1) * 10 ** -2.6)[0]
    return np.array([2 * f[ok], 2 * f[np.searchsorted(c, (1 - 10 ** -2.6) * c[-1])], 2 * f[np.searchsorted(c, .99 * c[-1])]]), 10 * np.log10(p[f > 250].sum() / p.sum()), p.sum() ** 2 / (p ** 2).sum() * FS / seg


N = 300000; v = np.random.default_rng(0).integers(0, M, N); base = 2 * ((v - np.r_[0, v[:-1]]) % M) - (M - 1)
lams = (99., 5, 3, 2, 1); W = {}
print(f"{'rule':14}{'wrap %':>7}{'26dB dens':>10}{'26dB tot':>9}{'99%':>6}{'>250 dB':>8}{'eff':>6}")
for l in lams:
    a = greedy(base, l); w, out, eff = widths(a); W[l] = w; print(f"{l:<14}{np.mean(abs(a) > 7) * 100:7.1f}{w[0]:10.0f}{w[1]:9.0f}{w[2]:6.0f}{out:8.2f}{eff:6.0f}", flush=True)

n = 30000; snrs = (-16.5, -15, -13.5, -10.5, -7.5)
print("\nbits a second against today, %, same clock | clock slowed to equal 26 dB density width | equal 26 dB total-power width | equal 99% width")
for l in lams[1:]:
    rows = []
    for seed in (3, 4):
        rng = np.random.default_rng(seed); d = rng.integers(0, M, n); noise = (rng.normal(size=(n + 1) * SPS) + 1j * rng.normal(size=(n + 1) * SPS)) / np.sqrt(2); row = []
        for s in snrs:
            e = 10 ** ((s + 10.5) / 10); r0 = rate(rule(99.), d, noise, e)[0]
            row.append([rate(rule(l), d, noise, e * q)[0] / q / r0 - 1 for q in (1, *(W[l] / W[99.]))])
        rows.append(row)
    r = 100 * np.array(rows); m, sp = r.mean(0), abs(r[0] - r[1]) / 2
    print(f"least turn {l}: width x{W[l][0] / W[99.][0]:.3f} / x{W[l][1] / W[99.][1]:.3f} / x{W[l][2] / W[99.][2]:.3f}")
    for i, s in enumerate(snrs): print(f"   {s:6} dB " + "   ".join(f"{m[i, j]:+5.2f} (+-{sp[i, j]:.2f})" for j in range(4)), flush=True)
