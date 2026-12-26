"""Ceilings (mutual information, ideal code, receiver knows the channel) for constant-power families in B Hz.
SNR is average signal power over noise in 3 kHz, as everywhere else in this project."""
import numpy as np
from scipy.special import ive
rng = np.random.default_rng(1); N = 400_000; B = 500.0
def bpsk(es):                       # bits per binary symbol, es = Es/N0 per symbol (array)
    n = rng.normal(0, np.sqrt(.5), es.shape); return 1 - np.mean(np.logaddexp(0, -4 * np.sqrt(es) * (np.sqrt(es) + n))) / np.log(2)
def fsk(es, M, coherent):
    r = np.sqrt(es)[:, None]
    if coherent:
        y = rng.normal(0, np.sqrt(.5), (len(es), M)); y[:, 0] += r[:, 0]; m = 2 * r * y
    else:
        y = (rng.normal(0, np.sqrt(.5), (len(es), M)) + 1j * rng.normal(0, np.sqrt(.5), (len(es), M))); y[:, 0] += r[:, 0]
        x = 2 * r * abs(y); m = np.log(ive(0, x)) + x
    d = m - m[:, :1]; mx = d.max(1, keepdims=True)
    return np.log2(M) - np.mean(mx[:, 0] + np.log(np.exp(d - mx).sum(1))) / np.log(2)
S = [-9, -6, -3, 0, 3, 6, 10]
for name, fade in (("steady", 0), ("fading", 1)):
    print(name); print(" snr3k  shannon   msk  8fsk-energy 8fsk-coh 8fsk-coh-half 16fsk-energy 32fsk-energy | Eb/N0 dB: shannon msk 8fsk-e")
    for s in S:
        g = rng.exponential(1, N) if fade else np.ones(N); sb = 10 ** (s / 10) * 3000 / B * g
        sh = B * np.mean(np.log2(1 + sb)); rs = B / 1.2; msk = rs * bpsk(sb * B / rs)
        f = {(M, c, k): (B * k / M) * fsk(sb * M / k, M, c) for M, c, k in ((8, 0, 1), (8, 1, 1), (8, 1, 2), (16, 0, 1), (32, 0, 1))}
        pn0 = 10 ** (s / 10) * 3000; e = lambda r: 10 * np.log10(pn0 / r)
        print(f"{s:>5} {sh:8.0f} {msk:6.0f} {f[8,0,1]:9.0f} {f[8,1,1]:9.0f} {f[8,1,2]:9.0f} {f[16,0,1]:9.0f} {f[32,0,1]:9.0f}      | {e(sh):5.1f} {e(msk):5.1f} {e(f[8,0,1]):5.1f}")
