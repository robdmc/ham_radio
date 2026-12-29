"""Finite-length trials on the model (known steady channel, white noise, no known symbols): how many data symbols a 1048-bit message needs.
Each message: one long noisy signal; decoding is tried on prefixes growing 4% a step (same grid for every design) until it reads.
Designs:
  turbo1 LABEL          today's turbo code, bits name absolute phases, one pass of the search then 12 decoder rounds
  turboL LABEL          the same, looped as the receiver does: 10 x (search with priors, 3 decoder rounds)
  rep LABEL d:share,..  bits name phase STEPS (signal = recursive inner code); outer code = each message bit simply repeated, bit m about w_m times the
                        average (shares are of message bits); decoder = search <-> sum of the copies, up to ITERS rounds
usage: sim.py SNR TRIALS SEED design args...   [iters=N]
"""
import sys, time, numpy as np, numba as nb
sys.path.insert(0, "/Users/rob/rob/repos/ham_radio/fountain_idea/explore")
import model as m
K = 1048; WHOLE = {-15.: .429, -12.: .735, -9.: 1.149, -6.: 1.602, -3.: 2.022, 0.: 2.416, 3.: 2.75, 6.: 2.93}


def grid(snr): n0 = K / WHOLE[snr] * .9; return [int(np.ceil(n0 * 1.04 ** i)) for i in range(60)]


def rep_stream(k, shares, n, seed=7):
    """Endless order for unequal repetition: bit m recurs at even intervals 1/w_m with a random start and jitter; returns the first n."""
    rng = np.random.default_rng(seed); d = np.array([a for a, _ in shares], float); f = np.array([b for _, b in shares]); cnt = np.floor(f / f.sum() * k).astype(int); cnt[np.argmax(cnt)] += k - cnt.sum()
    w = rng.permutation(np.repeat(d, cnt)); w = w / w.mean(); reps = int(np.ceil(n / k * w.max())) + 2; j = np.arange(reps)[None, :]; t = (j + rng.random((k, 1)) + .6 * (rng.random((k, reps)) - .5) * (j > 0)) / w[:, None]
    o = np.argsort(t.ravel(), kind="stable")[:n]; return (o // reps).astype(np.int64)


class Rep:
    def __init__(self, label, shares, nmax, iters=150):
        self.bm, self.place = m.bitmap(label); self.diff = True; self.src = rep_stream(K, shares, 3 * nmax); self.flip = np.random.default_rng(3).integers(0, 2, 3 * nmax); self.iters = iters
    def bits(self, u, n): return (u[self.src[:3 * n]] ^ self.flip[:3 * n]).reshape(n, 3)
    def decode(self, E, v0, n, u):
        """E covers symbol 0 (known) and n data symbols."""
        src, sign = self.src[:3 * n], 1. - 2 * self.flip[:3 * n]; la = np.zeros((n + 1, 3)); hist = []
        for it in range(self.iters):
            ext, _ = m.bcjr(E, np.vstack([np.full((1, 8), .125), m.to_syms(la[1:], self.bm)]), True, v0); x = np.clip(m.to_bits(ext, la, self.bm)[1:].ravel() * sign, -30, 30)
            tot = np.bincount(src, x, K); 
            if np.array_equal(tot < 0, u == 1): return it + 1
            la[1:] = (np.clip(tot[src] - x, -30, 30) * sign).reshape(n, 3); hist.append(np.mean(np.tanh(np.abs(tot) / 2)))
            if it >= 25 and hist[-1] - hist[-12] < 2e-3: return 0
        return 0


class Turbo:
    def __init__(self, label, nmax, loops, rounds=None, damp=1., sharp=1.):
        import gmsk
        self.bm, self.place = m.bitmap(label); self.diff = False; self.code = gmsk.Code(K, 3 * nmax); self.flip = np.random.default_rng(3).integers(0, 2, 3 * nmax); self.loops = loops
        self.rounds = rounds or (12 if loops == 1 else 3); self.damp, self.sharp = damp, sharp      # damp: what is fed back is scaled; sharp: the search is given likelihoods raised to this power (a front end that claims too much), its soft bits scaled back by 1 / sharp
    def bits(self, u, n): return (self.code.send(u)[:3 * n] ^ self.flip[:3 * n]).reshape(n, 3)
    def decode(self, E, v0, n, u):
        code = self.code; slot, sign = code.order[:3 * n], 1. - 2 * self.flip[:3 * n]; la = np.zeros((n + 1, 3)); state = np.zeros(K)
        if self.sharp != 1.: E = E ** self.sharp
        for loop in range(self.loops):
            ext, _ = m.bcjr(E, np.vstack([np.full((1, 8), .125), m.to_syms(la[1:], self.bm)]), False, v0); x = np.clip(m.to_bits(ext, la, self.bm)[1:].ravel() * sign, -40, 40) / self.sharp; c = np.bincount(slot, x, 5 * K)
            full, state = code.soft(c, state, self.rounds)
            if np.array_equal(full[:K] < 0, u == 1): return loop + 1
            la[1:] = (np.clip(np.clip(full[slot], -30, 30) - x, -30, 30) * sign * self.damp).reshape(n, 3)
        return 0


def run(design, snr, trials, seed, verbose=True):
    g = grid(snr); need, work, lo = [], [], None; t0 = time.time()
    for t in range(trials):
        rng = np.random.default_rng(1000 * seed + t); u = rng.integers(0, 2, K); i = max(0, lo - 3) if lo is not None else 0; first = i
        nmax = g[min(i + 30, len(g) - 1)]; b = np.vstack([rng.integers(0, 2, (1, 3)), design.bits(u, nmax)]); v = m.phases(b, (design.bm, design.place), design.diff); E, _ = m.hear(v, snr, rng); tries = 0
        while True:
            n = g[i]; tries += 1; it = design.decode(E[:n + 1], v[0], n, u)
            if it:
                if i == first and i > 0 and tries == 1: i -= 4; first = i = max(i, 0); tries = 0; continue      # read at the first size tried: start lower to be sure
                break
            i += 1
            if i >= len(g) or g[i] > nmax: n = np.nan; break
        need.append(n); lo = i if lo is None else min(lo, i)
        if verbose: print(f"   message {t}: {n} symbols, {K / n:.3f} bit/symbol, {it} rounds at the end, {tries} tries", flush=True)
    need = np.array(need, float); r = K / np.nanmean(need); return r, need, time.time() - t0


if __name__ == "__main__":
    snr, trials, seed, kind, label = float(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3]), sys.argv[4], sys.argv[5]; opt = dict(a.split("=") for a in sys.argv[6:] if "=" in a); nmax = grid(snr)[-1]
    if kind == "rep": shares = [(float(a.split(":")[0]), float(a.split(":")[1])) for a in sys.argv[6].split(",")]; d = Rep(label, shares, nmax, int(opt.get("iters", 150)))
    else: d = Turbo(label, nmax, 1 if kind == "turbo1" else int(opt.get("loops", 10)), int(opt["rounds"]) if "rounds" in opt else None, float(opt.get("damp", 1)), float(opt.get("sharp", 1)))
    r, need, sec = run(d, snr, trials, seed, "quiet" not in sys.argv)
    print(f"RESULT {' '.join(sys.argv[4:])} | SNR {snr}: {r:.3f} bit/data symbol ({100 * r / WHOLE[snr]:.0f}% of whole {WHOLE[snr]}), {np.sum(~np.isnan(need))} of {trials} read, symbols needed mean {np.nanmean(need):.0f} sd {np.nanstd(need):.0f}, {sec / trials:.1f} s of work a message", flush=True)
