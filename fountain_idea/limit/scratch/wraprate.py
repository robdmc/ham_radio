"""Carrying rate (bits a symbol, equally likely symbols, steady channel, known phase) with and without a whole-turn rule.
Forward sum over every path the sender could have taken (Arnold-Loeliger). Same data and noise for each rule."""
import sys
import numpy as np
from wrap import FS, SPS, M, Q, wave, measures


def rule(lam, far=2):
    def f(prev, b):
        c = b + 16 * np.arange(-far, far + 1); return int(c[np.argmin((c - prev) ** 2 + lam * c ** 2)])
    return f


def machine(f):
    """Tones the rule can reach, and for each tone and each data value the tone that follows."""
    tones, new = {-7, -5, -3, -1, 1, 3, 5, 7}, True
    while new:
        more = {f(p, 2 * d - 7) for p in tones for d in range(M)} - tones; new = bool(more); tones |= more
    tones = np.array(sorted(tones)); at = {a: i for i, a in enumerate(tones)}
    return tones, np.array([[at[f(p, 2 * d - 7)] for d in range(M)] for p in tones])


def rate(f, d, noise, esn0):
    tones, nxt = machine(f); nT = len(tones); n = len(d); a = np.zeros(n, int); i = np.zeros(n, int); p = int(np.flatnonzero(tones == 1)[0])      # sender starts as if the last tone was +1
    for k in range(n): p = nxt[p, d[k]]; i[k] = p; a[k] = tones[p]
    s = wave(a); var = SPS / esn0; y = s + noise[:len(s)] * np.sqrt(var)
    W = np.exp(1j * np.pi / M * (tones[:, None, None] * Q[None, None, SPS:] + tones[nxt][:, :, None] * Q[None, None, :SPS]))      # previous tone x data -> samples of one symbol interval
    Wc = W.conj().reshape(nT * M, SPS); turn = np.exp(-1j * np.pi / M * np.arange(2 * M)); T = np.arange(2 * M)
    dest = (((T[:, None] + tones[None, :]) % (2 * M))[:, :, None] * nT + nxt[None, :, :]).ravel()
    A = np.zeros((2 * M, nT)); A[int(a[0]) % (2 * M) * 0, i[0]] = 1; th = 0; true = 0.; total = 0.      # completed phase before symbol 0 is 0
    for k in range(1, n):
        c = (Wc @ y[k * SPS:(k + 1) * SPS]).reshape(nT, M) * (2 / var)
        true += (c[i[k - 1], d[k]] * turn[th]).real; th = (th + a[k - 1]) % (2 * M)
        g = (c[None] * turn[:, None, None]).real; top = g.max(); B = np.bincount(dest, (A[:, :, None] * np.exp(g - top) / M).ravel(), 2 * M * nT); z = B.sum(); A = (B / z).reshape(2 * M, nT); total += np.log(z) + top
    return (true - total) / (n - 1) / np.log(2), a


if __name__ == "__main__":
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 20000; rng = np.random.default_rng(3); d = rng.integers(0, M, n); noise = (rng.normal(size=(n + 1) * SPS) + 1j * rng.normal(size=(n + 1) * SPS)) / np.sqrt(2)
    snrs = (-16.5, -15, -13.5, -10.5, -7.5); rules = [("today", 99.)] + [(f"least turn {l}", l) for l in (5, 3, 2, 1)]
    print(f"{'rule':16}{'tones':>6}{'wrap %':>7}" + "".join(f"{s:>9}" for s in snrs) + "   (bits a symbol at SNR in 3 kHz; then % against today)")
    ref = None
    for name, lam in rules:
        f = rule(lam); r = []
        for s in snrs: v, a = rate(f, d, noise, 10 ** ((s + 10.5) / 10)); r.append(v)
        r = np.array(r); ref = r if ref is None else ref
        print(f"{name:16}{len(machine(f)[0]):6}{np.mean(abs(a) > 7) * 100:7.1f}" + "".join(f"{v:9.4f}" for v in r) + "   " + "".join(f"{100 * (v / w - 1):+7.2f}" for v, w in zip(r, ref)), flush=True)
