"""Shapes whose power varies, at equal PEAK power: phase / amplitude-and-phase keying through a root-raised-cosine filter.
For each alphabet and roll-off: peak over mean of a long run (the price), the two 26 dB widths, the symbol rate that puts the wider
reading at 500 Hz, then bit/s = symbol rate x the alphabet's rate at Es/N0 = snr3k * 3000 / Rs / (peak over mean).
No memory (root raised cosine, matched filter), so the rates are the standard ones: 'whole' = symbol-wise, 'bits' = Gray bit-wise.
Writes linear.json."""
import json
import numpy as np
from scipy.signal import fftconvolve
from engine import N, SNRS, widths, shannon


def rrc(alpha, span, n=N):
    t = np.arange(-span * n, span * n + 1) / n; out = np.empty_like(t)
    for i, x in enumerate(t):
        if abs(x) < 1e-9: out[i] = 1 - alpha + 4 * alpha / np.pi
        elif abs(abs(x) - 1 / (4 * alpha)) < 1e-9: out[i] = alpha / np.sqrt(2) * ((1 + 2 / np.pi) * np.sin(np.pi / (4 * alpha)) + (1 - 2 / np.pi) * np.cos(np.pi / (4 * alpha)))
        else: out[i] = (np.sin(np.pi * x * (1 - alpha)) + 4 * alpha * x * np.cos(np.pi * x * (1 + alpha))) / (np.pi * x * (1 - (4 * alpha * x) ** 2))
    return out / np.sqrt((out ** 2).sum())


def gray(b): v = np.arange(1 << b); return v ^ v >> 1


def psk(M): lab = np.empty(M, int); lab[:] = gray(M.bit_length() - 1); return np.exp(2j * np.pi * (np.arange(M) + .5 * (M == 4)) / M), lab


def qam(M):
    m = int(np.sqrt(M)); b = m.bit_length() - 1; lev = 2 * np.arange(m) - (m - 1); g = gray(b); x = (lev[:, None] + 1j * lev[None, :]).ravel(); lab = ((g[:, None] << b) | g[None, :]).ravel(); return x / np.sqrt(np.mean(abs(x) ** 2)), lab


def apsk(rings, radii):
    x = np.concatenate([r * np.exp(2j * np.pi * (np.arange(m) + .5) / m) for m, r in zip(rings, radii)]); return x / np.sqrt(np.mean(abs(x) ** 2)), None


GH = np.polynomial.hermite.hermgauss(48)


def rate(x, lab, esn0):
    """(symbol-wise, Gray bit-wise) bits a symbol of alphabet x (mean power 1) in complex noise, by Gauss-Hermite."""
    z, w = GH; nz = (z[:, None] + 1j * z[None, :]).ravel() / np.sqrt(esn0); ww = (w[:, None] * w[None, :]).ravel() / np.pi; M = len(x)
    d = -esn0 * abs(x[:, None, None] + nz[None, :, None] - x[None, None, :]) ** 2; top = d.max(2, keepdims=True); e = np.exp(d - top); L = np.log2(e.sum(2)) + top[:, :, 0] / np.log(2)      # sent x noise
    own = -esn0 * abs(nz) ** 2 / np.log(2); cm = np.log2(M) - np.mean((L - own[None]) @ ww)
    if lab is None: return cm, np.nan
    b = M.bit_length() - 1; bi = 0.
    for j in range(b):
        bit = (lab >> j) & 1; same = bit[:, None] == bit[None, :]; Ls = np.log2((e * same[:, None, :]).sum(2)) + top[:, :, 0] / np.log(2); bi += 1 - np.mean((L - Ls) @ ww)
    return cm, bi


ALPH = {"2 phases": psk(2), "4 phases": psk(4), "8 phases": psk(8), "16 phases": psk(16), "16 rings 4+12": apsk((4, 12), (1, 2.7)), "16 square": qam(16),
        "32 rings 4+12+16": apsk((4, 12, 16), (1, 2.64, 4.64)), "64 square": qam(64)}


def wave(name, alpha, ns, rng, kind=""):
    x, _ = ALPH[name]; a = x[rng.integers(0, len(x), ns)]; g = rrc(alpha, 32 if alpha < .3 else 16)
    if kind == "pi/4": a = a * np.exp(.25j * np.pi * (np.arange(ns) % 2))
    up = np.zeros(ns * N, complex)
    if kind == "offset": up[::N] = a.real; up[N // 2::N] += 1j * a.imag
    else: up[::N] = a
    return fftconvolve(up, g)[64 * N:-64 * N]


if __name__ == "__main__":
    rng = np.random.default_rng(0); out = []; snr = np.array(SNRS)
    print("check: 4 phases at Es/N0 0 dB should be 2 x 0.4859 = 0.972 (two binary channels at 3 dB):", np.round(rate(*ALPH["4 phases"], 1.), 4), "; 64 square at 40 dB:", np.round(rate(*ALPH["64 square"], 1e4), 4))
    print(f"{'alphabet':22}{'roll':>5}{'peak/mean':>10}{'99.99%':>8}{'dens/Rs':>8}{'tot/Rs':>7}{'Rs':>7}  bit/s at " + " ".join(f"{s:>5}" for s in SNRS))
    for name, kind in [(k, "") for k in ALPH] + [("4 phases", "offset"), ("4 phases", "pi/4")]:
        for alpha in (.1, .2, .35, .5, .75, 1.):
            s = wave(name, alpha, 200000, rng, kind); p = abs(s) ** 2; papr = p.max() / p.mean(); p9999 = np.quantile(p, .9999) / p.mean(); wd, wt, w99 = widths(s); Rs = 500 / max(wd, wt)
            x, lab = ALPH[name]; r = np.array([rate(x, lab, 10 ** (v / 10) * 3000 / Rs / papr) for v in snr])
            out.append(dict(name=f"{name} {kind}".strip(), alpha=alpha, papr=10 * np.log10(papr), papr9999=10 * np.log10(p9999), wd=wd, wt=wt, w99=w99, Rs=Rs, whole=(r[:, 0] * Rs).tolist(), bits=(r[:, 1] * Rs).tolist()))
            print(f"{out[-1]['name']:22}{alpha:5.2f}{out[-1]['papr']:10.2f}{out[-1]['papr9999']:8.2f}{wd:8.3f}{wt:7.3f}{Rs:7.1f}            " + " ".join(f"{v:5.0f}" for v in r[:, 0] * Rs), flush=True)
    json.dump(out, open("linear.json", "w"))
