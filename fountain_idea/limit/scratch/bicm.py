"""What a binary code can collect from the 8-phase signal, against what the signal carries.
Steady channel, known phase, white noise, equally likely symbols; today's glide (half sine over two symbols) or any (tones, samples per symbol).
  whole    : everything the signal carries (forward sum over all histories)                      -> limit for any code
  symbol   : one symbol at a time, neighbours unknown                                            -> limit for a code over 8-valued symbols, one pass
  bits     : one bit at a time, everything else unknown                                          -> limit for a binary code, one pass
  bits+    : one bit at a time, every other bit known                                            -> what a binary code sees at the end of a perfect loop
"""
import sys
import numpy as np


def glide(sps, L=2):
    t = (np.arange(L * sps) + .5) / sps - L / 2; g = np.where(abs(t) < 1, np.cos(np.pi * t / 2), 0); return np.cumsum(g / g.sum())


def labels(M, kind):
    v = np.arange(M)
    if kind == "gray": return v ^ v >> 1
    if kind == "natural": return v
    raise ValueError(kind)


def run(M, sps, n, snr3k, seed, label="gray", rate=None):
    """snr3k: SNR in 3 kHz, dB. Returns bits a symbol by each reading."""
    Q = glide(sps); b = M.bit_length() - 1; rng = np.random.default_rng(seed); v = rng.integers(0, M, n); a = 2 * ((v - np.r_[0, v[:-1]]) % M) - (M - 1)
    x = np.zeros((n + 1) * sps); x[:n * sps:sps] = a; s = np.exp(1j * np.pi / M * np.cumsum(np.convolve(x, np.diff(np.r_[0, Q]))[:len(x)]))
    rate = rate or 8000 / sps; esn0 = 10 ** (snr3k / 10) * 3000 / rate; var = sps / esn0
    y = s + (rng.normal(size=len(s)) + 1j * rng.normal(size=len(s))) * np.sqrt(var / 2)
    k = np.arange(n); y = (y[:n * sps].reshape(n, sps) * np.exp(1j * np.pi * (M - 1) / M * (k - 1))[:, None])      # steady drift removed, interval by interval
    p = np.arange(M); X0 = np.exp(1j * np.pi / M * ((2 * p[:, None, None] - (M - 1)) * Q[None, None, sps:] + (2 * p[None, :, None] - (M - 1)) * Q[None, None, :sps]))      # last step, this step -> samples
    c = (y @ X0.conj().reshape(M * M, sps).T).reshape(n, M, M) * (2 / var)
    v0, v1, v2 = np.meshgrid(p, p, p, indexing="ij"); rot = np.exp(-2j * np.pi * p / M)
    G = (c[:, (v1 - v0) % M, (v2 - v1) % M] * rot[v0][None]).real.astype(np.float64)      # n x M x M x M: log weight of (two back, one back, this) in interval k
    # forwards and backwards over states (one back, this)
    A = np.zeros((n, M, M)); A[0, 0, v[0]] = 1; total = 0.
    for i in range(1, n):
        g = G[i]; top = g.max(); t = np.einsum("ab,abc->bc", A[i - 1], np.exp(g - top)) / M; z = t.sum(); A[i] = t / z; total += np.log(z) + top
    true = G[k[1:], np.r_[0, v[:-2]], v[:-1], v[1:]].sum(); whole = (true - total) / (n - 1) / np.log(2)
    B = np.zeros((n, M, M)); B[n - 1] = 1. / (M * M)
    for i in range(n - 1, 0, -1):
        g = G[i]; t = np.einsum("bc,abc->ab", B[i], np.exp(g - g.max())); B[i - 1] = t / t.sum()
    post = np.einsum("kab,kab->kb", A, B); post /= post.sum(1, keepdims=True); use = np.arange(3, n - 3)
    lab = labels(M, label); bit = (lab[:, None] >> np.arange(b - 1, -1, -1)) & 1      # phase x bit
    info = lambda P: np.log2(M) + np.mean(np.log2(P[use, v[use]]))
    def bits(P): return sum(1 + np.mean(np.log2(np.where(bit[v[use], j] == 1, P[use] @ bit[:, j], P[use] @ (1 - bit[:, j])))) for j in range(b))
    # neighbours known: three intervals touch symbol i
    u = use; w = p[None, :]; lg = G[u[:, None], v[u - 2][:, None], v[u - 1][:, None], w] + G[u[:, None] + 1, v[u - 1][:, None], w, v[u + 1][:, None]] + G[u[:, None] + 2, w, v[u + 1][:, None], v[u + 2][:, None]]
    Pg = np.exp(lg - lg.max(1, keepdims=True)); Pg /= Pg.sum(1, keepdims=True); full = np.zeros((n, M)); full[u] = Pg
    plus = 0.
    for j in range(b):
        other = lab ^ (1 << (b - 1 - j)); pair = np.argsort(lab)[other]      # the phase whose label differs only in bit j
        plus += 1 + np.mean(np.log2(Pg[np.arange(len(u)), v[u]] / (Pg[np.arange(len(u)), v[u]] + Pg[np.arange(len(u)), pair[v[u]]])))
    return dict(whole=whole, symbol=info(post), bits=bits(post), symbol_known=info(full), bits_known=bits(full), bits_plus=plus, rate=rate)


if __name__ == "__main__":
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 20000
    print(f"{'signal':26}{'SNR':>6}{'whole':>8}{'symbol':>8}{'bits':>8}{'bits/whole':>11}{'sym/whole':>10}{'bits+':>8}{'whole b/s':>10}{'bits b/s':>9}")
    for name, M, sps, lab in (("8 phases, Gray", 8, 30, "gray"), ("8 phases, counting", 8, 30, "natural"), ("4 phases, Gray, 24/sym", 4, 24, "gray")):
        for snr in (-16.5, -15, -13.5, -10.5, -7.5, -4.5, 0):
            r = [run(M, sps, n, snr, seed, lab) for seed in (1, 2)]; m = {q: np.mean([e[q] for e in r]) for q in r[0]}
            print(f"{name:26}{snr:6}{m['whole']:8.3f}{m['symbol']:8.3f}{m['bits']:8.3f}{m['bits'] / m['whole']:11.3f}{m['symbol'] / m['whole']:10.3f}{m['bits_plus']:8.3f}{m['whole'] * m['rate']:10.0f}{m['bits'] * m['rate']:9.0f}", flush=True)
