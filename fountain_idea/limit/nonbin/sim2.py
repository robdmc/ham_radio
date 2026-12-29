"""The code over 2^p-valued symbols on the model of limit/iterate (known steady path, white noise, no known symbols): how many data symbols a 1048-bit message needs,
when the search and the code exchange likelihoods of WHOLE field symbols (g consecutive signal symbols each; nothing is ever read a bit at a time).
Same procedure as limit/iterate/sim.py (prefixes growing 4% a step from 0.9 of what the signal carries; seeds 1000 * SEED + t), so its turbo figures compare directly.
  nb    M sps g [p.. options]   field of M^g values; each sent unit (a code symbol times its multiplier) is g signal symbols naming absolute phases, top digit first
  turbo M sps VARIANT           the looped turbo code (10 x (search with priors, 3 rounds)), bits naming absolute phases, Gray for 8; VARIANT of limit/code/lowcode.py (now, g11)
usage: sim2.py SNR TRIALS SEED nb|turbo M sps ... [loops=N rounds=N dc=3 coef= mult= back=1. exch=group|sym] [quiet]
"""
import sys, time, numpy as np, numba
sys.path[:0] = ["/Users/rob/rob/repos/ham_radio/fountain_idea/explore", "/Users/rob/rob/repos/ham_radio/fountain_idea/limit/iterate", "/Users/rob/rob/repos/ham_radio/fountain_idea/limit/code"]
import model as m, nb
K = 1048
WHOLE = {(8, 30): {-15.: .429, -12.: .735, -9.: 1.149, -6.: 1.602, -3.: 2.022, 0.: 2.416, 3.: 2.75, 6.: 2.93}, (2, 20): {}}


def whole(M, sps, snr):
    w = WHOLE[M, sps]
    if snr not in w: w[snr] = float(np.mean([m.whole(snr, 20000, s, M, sps) for s in range(2)]))
    return w[snr]


@numba.njit(cache=True, fastmath=True)
def bcjr_group(E, pr, g, v0):
    """E: (1 + T g) x M x M x M (interval 0 holds the known first symbol v0); pr: T x M^g priors on each group's value (digits = absolute phases, first symbol on top).
    Returns T x M^g: what the signal says of each group's value, its own prior left out. Needs g >= 2."""
    M = E.shape[1]; T, q = pr.shape; A = np.zeros((M, M)); A[0, v0] = 1.; al = np.zeros((T, q)); a1 = np.zeros((M, M)); out = np.zeros((T, q)); tmp = np.zeros(q); MM = M * M
    for t in range(T):
        i = 1 + t * g; a1[:] = 0.
        for a in range(M):
            for b in range(M):
                w = A[a, b]
                if w < 1e-200: continue
                for c in range(M): a1[c, b] += w * E[i, a, b, c]
        for c1 in range(M):
            for c2 in range(M):
                s = 0.
                for b in range(M): s += a1[c1, b] * E[i + 1, b, c1, c2]
                tmp[c1 * M + c2] = s
        n = MM
        for j in range(3, g + 1):
            for idx in range(n * M - 1, -1, -1): par = idx // M; tmp[idx] = tmp[par] * E[i + j - 1, (par // M) % M, par % M, idx % M]
            n *= M
        A[:] = 0.; z = 0.
        for idx in range(q): al[t, idx] = tmp[idx]; w = tmp[idx] * pr[t, idx]; A[(idx // M) % M, idx % M] += w; z += w
        z = 1. / (z + 1e-300)
        for a in range(M):
            for b in range(M): A[a, b] *= z
    B = np.full((M, M), 1. / MM); zeta = np.zeros((M, M))
    for t in range(T - 1, -1, -1):
        i = 1 + t * g; z = 0.
        for idx in range(q): w = B[(idx // M) % M, idx % M]; o = al[t, idx] * w; out[t, idx] = o; z += o; tmp[idx] = pr[t, idx] * w
        z = 1. / (z + 1e-300)
        for idx in range(q): out[t, idx] = out[t, idx] * z + 1e-30
        n = q
        for j in range(g, 2, -1):
            n //= M
            for par in range(n):
                s = 0.
                for c in range(M): s += E[i + j - 1, (par // M) % M, par % M, c] * tmp[par * M + c]
                tmp[par] = s
        for b in range(M):
            for c1 in range(M):
                s = 0.
                for c2 in range(M): s += E[i + 1, b, c1, c2] * tmp[c1 * M + c2]
                zeta[b, c1] = s
        z = 0.
        for a in range(M):
            for b in range(M):
                s = 0.
                for c1 in range(M): s += E[i, a, b, c1] * zeta[b, c1]
                B[a, b] = s; z += s
        z = 1. / (z + 1e-300)
        for a in range(M):
            for b in range(M): B[a, b] = B[a, b] * z + 1e-200
    return out


@numba.njit(cache=True, fastmath=True)
def spread(post, ll, sym, r, mul, back):
    """What the code and the other copies say of each sent unit: the symbol's posterior less the unit's own evidence, as priors for the search."""
    T, q = ll.shape; pr = np.zeros((T, q))
    for t in range(T):
        s, f = sym[t], r[t]; top = -1e300
        for a in range(q): c = mul[f, a]; pr[t, c] = back * (post[s, a] - ll[t, c]); top = max(top, pr[t, c])
        z = 0.
        for c in range(q): pr[t, c] = np.exp(pr[t, c] - top); z += pr[t, c]
        for c in range(q): pr[t, c] = pr[t, c] / z + 1e-30
    return pr


class NB:
    def __init__(self, M, sps, g, loops=30, rounds=4, back=1., exch="group", **kw):
        self.M, self.sps, self.g, self.loops, self.rounds, self.back, self.exch = M, sps, g, loops, rounds, back, exch; self.code = nb.Code(K, g * (M.bit_length() - 1), **kw)
    def phases(self, u, n):
        T = n // self.g; code = self.code; sym, r = code.stream(T); c = code.mul[r, code.encode(u)[sym]]; return ((c[:, None] // self.M ** np.arange(self.g - 1, -1, -1)) % self.M).ravel()
    def decode(self, E, v0, n, u):
        code = self.code; T = n // self.g; q = code.q; sym, r = code.stream(T); pr = np.full((T, q), 1. / q); c2v = np.full((code.M * code.dc, q), 1. / q); E = E[:1 + T * self.g]
        for loop in range(self.loops):
            if self.exch == "group": ll = np.log(bcjr_group(E, pr, self.g, v0))
            else:                                            # exch=sym: the search as it is today, one signal symbol at a time: priors and likelihoods of a group are products over its symbols
                g, M = self.g, self.M; shape = (T,) + (M,) * g; P = pr.reshape(shape); prs = np.stack([P.sum(tuple(a for a in range(1, g + 1) if a != j + 1)) for j in range(g)], 1).reshape(T * g, M); prs /= prs.sum(1, keepdims=True)
                ext, _ = m.bcjr(E, np.vstack([np.full((1, M), 1. / M), prs]), False, v0); le = np.log(ext[1:]).reshape(T, g, M); ll = np.zeros(shape)
                for j in range(g): ll = ll + le[:, j].reshape((T,) + (1,) * j + (M,) + (1,) * (g - 1 - j))
                ll = ll.reshape(T, q)
            tot = code.gather(ll, T); hard, it, ok = code.decode(tot, self.rounds, c2v)
            if ok: return loop + 1 if np.array_equal(code.message(hard), u) else 0
            post = tot + np.log(c2v[code.ve[:, 0]]) + np.log(c2v[code.ve[:, 1]]); pr = spread(post, ll, sym, r, code.mul, self.back)
        return 0


class Turbo:
    """limit/iterate/sim.py:Turbo for any number of phases and any variant of the turbo code."""
    def __init__(self, M, sps, variant, nmax, loops=10, rounds=3):
        import lowcode
        self.M, self.sps, self.g, self.b = M, sps, 1, M.bit_length() - 1; self.bm, self.place = m.bitmap("gray" if M == 8 else list(range(M)), M); self.code = lowcode.Code(K, self.b * nmax, variant); self.flip = np.random.default_rng(3).integers(0, 2, self.b * nmax); self.loops, self.rounds = loops, rounds
    def phases(self, u, n): b = self.b; return m.phases((self.code.send(u)[:b * n] ^ self.flip[:b * n]).reshape(n, b), (self.bm, self.place), False, self.M)
    def decode(self, E, v0, n, u):
        code, b = self.code, self.b; slot, sign = code.order[:b * n], 1. - 2 * self.flip[:b * n]; la = np.zeros((n + 1, b)); state = None
        for loop in range(self.loops):
            ext, _ = m.bcjr(E, np.vstack([np.full((1, self.M), 1. / self.M), m.to_syms(la[1:], self.bm)]), False, v0); x = np.clip(m.to_bits(ext, la, self.bm)[1:].ravel() * sign, -40, 40); c = np.bincount(slot, x, code.N)
            full, state = code.soft(c, state, self.rounds)
            if np.array_equal(full[:K] < 0, u == 1): return loop + 1
            la[1:] = (np.clip(np.clip(full[slot], -30, 30) - x, -30, 30) * sign).reshape(n, b)
        return 0


def grid(M, sps, snr, g): n0 = K / whole(M, sps, snr) * .9; return [int(np.ceil(n0 * 1.04 ** i / g)) * g for i in range(60)]


def run(d, snr, trials, seed, verbose=True):
    M, sps = d.M, d.sps; g = grid(M, sps, snr, d.g); need, lo = [], None; t0 = time.time()
    for t in range(trials):
        rng = np.random.default_rng(1000 * seed + t); u = rng.integers(0, 2, K); i = max(0, lo - 3) if lo is not None else 0; first = i
        nmax = g[min(i + 30, len(g) - 1)]; v = np.r_[rng.integers(0, M), d.phases(u, nmax)]; E, _ = m.hear(v, snr, rng, M, sps); tries = 0
        while True:
            n = g[i]; tries += 1; it = d.decode(E[:n + 1], v[0], n, u)
            if it:
                if i == first and i > 0 and tries == 1: i -= 4; first = i = max(i, 0); tries = 0; continue
                break
            i += 1
            if i >= len(g) or g[i] > nmax: n = np.nan; break
        need.append(n); lo = i if lo is None else min(lo, i)
        if verbose: print(f"   message {t}: {n} symbols, {K / n:.3f} bit/symbol, {it} loops at the end, {tries} tries", flush=True)
    need = np.array(need, float); return K / np.nanmean(need), need, time.time() - t0


if __name__ == "__main__":
    snr, trials, seed, kind, M, sps = float(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3]), sys.argv[4], int(sys.argv[5]), int(sys.argv[6]); opt = dict(a.split("=") for a in sys.argv[7:] if "=" in a); W = whole(M, sps, snr)
    if kind == "nb":
        kw = {a: opt[a] for a in ("coef", "mult", "first") if a in opt}; kw.update({a: int(opt[a]) for a in ("dc", "seed", "base") if a in opt})
        d = NB(M, sps, int(sys.argv[7]), int(opt.get("loops", 30)), int(opt.get("rounds", 4)), float(opt.get("back", 1)), opt.get("exch", "group"), **kw)
    else: d = Turbo(M, sps, sys.argv[7], grid(M, sps, snr, 1)[-1], int(opt.get("loops", 10)), int(opt.get("rounds", 3)))
    r, need, sec = run(d, snr, trials, seed, "quiet" not in sys.argv)
    print(f"RESULT {' '.join(sys.argv[4:])} | SNR {snr}: {r:.3f} bit/data symbol ({100 * r / W:.1f}% of whole {W:.3f}), {np.sum(~np.isnan(need))} of {trials} read, symbols needed mean {np.nanmean(need):.0f} sd {np.nanstd(need):.0f}, 50% point {K / np.nanmedian(need):.3f}, {sec / trials:.1f} s of work a message", flush=True)
