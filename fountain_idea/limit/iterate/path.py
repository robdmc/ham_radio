"""Round 3: path knowledge from the unknown symbols, on a snapshot of the integrator's modem (limit/iterate/fsnap = limit/final as of 00:57, 2026-12-29).
bench: --modem iterate.path:best      What differs from limit/final/modem.py is set out in CHANGES.md.
"""
import os, sys
from functools import lru_cache
import numba as nb, numpy as np
from scipy.linalg import solveh_banded
HERE = os.path.dirname(os.path.abspath(__file__))
for p in (HERE, os.path.join(os.path.dirname(os.path.dirname(HERE)), "explore")):
    if p not in sys.path: sys.path.insert(0, p)
from fsnap import modem as fm, stream

import gmsk
from fsnap.stream import TAPS, NEAR, moved, smooth, search, table, maps, believed


@nb.njit(cache=True, fastmath=True)
def gather2(y, S, w, A2, t2, w2, h, K):
    """explore/gmsk.py _gather with further equations per sample: A2[m, u] . path ~ t2[m, u], weight w2[m, u] (unused where the weight is 0)."""
    n, D = S.shape; W = 4 * D; ab = np.zeros((W, K * D), np.complex128); v = np.zeros(K * D, np.complex128); B = np.zeros((n, 4)); at = np.zeros(n, np.int64); row = np.zeros(W, np.complex128)
    for m in range(n):
        x = m / h; q = min(int(x), K - 4); x -= q; at[m] = q; B[m, 0] = (1 - x) ** 3 / 6; B[m, 1] = 2 / 3 - x * x + x ** 3 / 2; x = 1 - x; B[m, 2] = 2 / 3 - x * x + x ** 3 / 2; x = 1 - x; B[m, 3] = x ** 3 / 6
        for i in range(4):
            for d in range(D): row[i * D + d] = B[m, i] * S[m, d]
        for i in range(W):
            c = row[i].conjugate() * w[m]; v[q * D + i] += c * y[m]
            for j in range(i + 1): ab[i - j, q * D + j] += c * row[j]
        for u in range(A2.shape[1]):
            if w2[m, u] <= 0: continue
            for i in range(4):
                for d in range(D): row[i * D + d] = B[m, i] * A2[m, u, d]
            for i in range(W):
                c = row[i].conjugate() * w2[m, u]; v[q * D + i] += c * t2[m, u]
                for j in range(i + 1): ab[i - j, q * D + j] += c * row[j]
    return ab, v, B, at


@lru_cache(maxsize=512)
def drift(K, h, f):
    """explore/gmsk.py drift with the fading rates it expects multiplied by f."""
    alike = lambda d: .75 * np.exp(-2 * (np.pi * .25 * f * d) ** 2) + .25 * np.exp(-2 * (np.pi * .8 * f * d) ** 2)
    r1, r2 = alike(h), alike(2 * h); a, b = np.linalg.solve([[1, r1], [r1, 1]], [r1, r2]); v = 1 - a * r1 - b * r2; Q = np.zeros((K, K)); Q[:2, :2] = np.linalg.inv([[1, r1], [r1, 1]])
    for k in range(2, K): c = np.array([-b, -a, 1.]); Q[k - 2:k + 1, k - 2:k + 1] += np.outer(c, c) / v
    return np.array([np.r_[np.diag(Q, j), np.zeros(j)] for j in range(3)])


NONE = (np.zeros((1, 0, 5), complex), np.zeros((1, 0), complex), np.zeros((1, 0)))


def fit2(y, S, w, power, R, A2=None, t2=None, w2=None, f=1.):
    """explore/gmsk.py fit_path with further equations and with the fading rates expected multiplied by f."""
    n, D = S.shape
    if A2 is None: A2, t2, w2 = np.zeros((n, 0, D), complex), np.zeros((n, 0), complex), np.zeros((n, 0))
    K = max(1, int(np.ceil(n / R / gmsk.KNOT))) + 3; h = n / (K - 3); ab, v, B, at = gather2(y, S, w, A2, t2, w2, h, K); Q = drift(K, round(h / R, 6), f)
    for j in range(3): ab[j * D] += (Q[j][:, None] / power).ravel()
    x = solveh_banded(ab, v, lower=True, check_finite=False).reshape(K, D); return sum(B[:, i, None] * x[at + i] for i in range(4))


@lru_cache
def rho(kind, lags=8, n=40000):
    """Mean of s[m] * s[m + lag] over random symbols, by position of m within the symbol: what the signal times itself carries whatever the data. Rows: position; columns: lag -lags..lags."""
    M, sps, dec, _, L = stream.KINDS[kind]; spr = sps // dec; v = np.random.default_rng(1).integers(0, M, n); s = believed(np.eye(M)[v], table(kind), L, spr)[L * spr:]; m = np.arange(lags, len(s) - lags)
    return np.array([[np.mean((s[m] * s[m + d])[(m % spr) == j]) for d in range(-lags, lags + 1)] for j in range(spr)])


BASE = dict(rule="ladder", passes=16, skip=4., weak=200., parity="g11")
FINAL_WEAK = dict(**BASE, plan=(("8hs2", 4.5), ("2rc3", None)))      # the integrator's `final` of 00:57, since 01:52 its `final_weak`
FINAL = dict(**BASE, plan=(("8hs22", .6), ("4hs22", 4.5), ("2rc3s", None)))      # the integrator's `final` since 01:52: filtered 8-phase opening, filtered 4 phases, then 2


class Path(fm.Modem):
    """genie: the path fit, noise estimate and echo removal are given the true symbols (set .truth = phases of the whole stream before receive)."""
    def __init__(self, *a, genie=False, pre=2, kno=1, trust=None, nda=0, ndaw=.5, lags=(0,), modes=False, stiff=1., adapt=False, cands=(.15, .3, .6, 1.), margin=3., after=False, more=4, own2=False, sure=0., surew=0., damp=.8, **k):
        """pre: path refinements from guesses before the first decode (as built 2); kno: known-symbols-only fits (as built 1); trust: power the guesses are raised to, by alphabet size (as built .5 for all);
        nda: in every path fit, this many further fits that also use the 2-phase samples multiplied by themselves and by their neighbours `lags` samples on (0: as built); ndaw: weight of those equations;
        stiff: the fading rates the fit expects, times this; adapt: stiff chosen per try from `cands` by how well each predicts known runs it was not shown (it must beat 1 by `margin`);
        after: every try is first made exactly as the integrator's `final` makes it; only if that does not read is it made again with the changes here. So no signal is read later than `final` reads it."""
        super().__init__(*a, **k); self.genie, self.truth, self.pre, self.kno, self.trust, self.nda, self.ndaw, self.lags, self.modes, self.stiff = genie, None, pre, kno, trust or {}, nda, ndaw, tuple(lags), modes, stiff
        self.adapt, self.cands, self.margin, self.after, self.stiff0, self.chosen, self.more, self.own2, self.sure, self.surew, self.damp = adapt, cands, margin, after, stiff, [], more, own2, sure, surew, damp

    def products(self, z, H, noise, var, nsym):
        """For every sample of a 2-phase part whose symbol is not known, and every lag u in self.lags: the equation that z[m] z[m + u] gives for the path, made linear about the path H in hand.
        mean of z[m] z[m + u] = sum over copies d, e of H[d] H[e] R[d, e], R = mean of s[m - d] s[m + u - e], which does not depend on the data; the noise adds nothing to it, coloured or not."""
        N, D = H.shape; J = len(self.lags); A2 = np.zeros((N, J, D), complex); t2 = np.zeros((N, J), complex); w2 = np.zeros((N, J))
        for p, k, m in self.heard_parts(nsym):
            if p.M != 2: continue
            r = rho(p.kind); lo, hi = m.start + (p.L + 1) * p.spr, min(m.stop, N) - 4 - max(self.lags); i = np.arange(lo, hi)
            if len(i) < 8: continue
            h = H[i]; P = np.sum(abs(h) ** 2, 1); T = np.array([self.turn[i - v] for v in TAPS]).T
            for j, u in enumerate(self.lags):
                Tu = np.array([self.turn[i + u - v] for v in TAPS]).T; R = np.array([[T[:, a] * Tu[:, b] * r[(i - TAPS[a] - p.m0) % p.spr, u + TAPS[a] - TAPS[b] + 8] for b in range(D)] for a in range(D)]).transpose(2, 0, 1)      # samples x copies x copies
                A2[i, j] = np.einsum("ma,mab->mb", h, R) + np.einsum("mb,mab->ma", h, R); q = np.einsum("ma,mab,mb->m", h, R, h); t2[i, j] = z[i] * z[i + u] + q
                w2[i, j] = self.ndaw * np.sqrt(var[i] * var[i + u]) / ((4 if u == 0 else 2) * P * noise[i] + (2 if u == 0 else 1) * noise[i] ** 2 + P * P)
        return A2, t2, w2

    def listen(self, z, P, prior, now=None, heard=True):
        """limit/final/stream.py Cpm.listen, plus: genie; nda (equations from the 2-phase samples times themselves); modes (the path fitted as a few patterns across the
        five copies, the patterns and their strengths learned from the last fit, in place of five separate copies each with its own strength)."""
        if self.genie: P, heard = np.eye(self.wide)[self.truth[:len(P)]], True
        if not (self.nda or self.modes or self.stiff != 1. or self.sure): return super().listen(z, P, prior, now, heard)
        N = len(z); D = len(TAPS); total = np.mean(abs(z) ** 2)
        noise, strength, power = now or (np.full(N, total / 2), np.full(N, total / 2), np.full(D, total / D / 2)); U = None
        if isinstance(power, tuple): power, U = power
        s = self.believed(P); s = np.r_[s, np.zeros(N + 8)][:N + 8]; S = np.array([moved(s, v)[:N] for v in TAPS]).T; var = np.maximum(0, 1 - abs(s[:N]) ** 2); w0 = 1 / (noise + strength * var)
        G = S if U is None else S @ U                         # what each pattern would bring, sample by sample
        C = fit2(z, G, w0, power, self.R, f=self.stiff); H = C if U is None else C @ U.T
        for _ in range(self.nda):
            A2, t2, w2 = self.products(z, H, noise, var, len(P)); C = fit2(z, G, w0, power, self.R, A2 if U is None else A2 @ U, t2, w2, self.stiff); H = C if U is None else C @ U.T
        if self.modes:
            lam, U = np.linalg.eigh(H.T @ H.conj() / N); power = np.maximum(lam, 1e-3 * lam.sum()); G = S @ U; keep = (power, U)      # patterns: the directions in which the fitted path has its power
        else: power = np.mean(abs(H) ** 2, 0); power = np.maximum(power, 1e-3 * power.sum()); keep = power
        strength = np.sum(abs(H) ** 2, 1); left = abs(z - np.sum(H * S, 1)) ** 2 + (strength * var if heard else -strength * var); sure = np.ones(N) if heard else (1 - var) ** 2 + .02
        floor = .02 * total; mean = max(floor, np.sum(left * sure) / np.sum(sure)); noise = np.maximum((smooth(left * sure, 16) * 33 + mean * 4) / (smooth(sure, 16) * 33 + 4), .3 * mean) + .003 * strength
        seen = np.array([smooth(abs(G[:, i]) ** 2 / (noise + strength * var), self.reach) * (2 * self.reach + 1) for i in range(D)]).T; doubt = np.sum(1 / (1 / power + seen), 1)
        Hs = H
        if self.sure:                                         # round 4: how far the fitted path can be trusted, moment by moment (see CHANGES.md)
            g = np.maximum(smooth(strength, int(self.surew * self.R)) if self.surew else strength, 1e-12); W = g.mean() / (g.mean() + doubt.mean()); keepf = np.maximum(0, 1 - self.sure * W * doubt / g); Hs = H * (keepf / W)[:, None]; doubt = keepf * doubt / W; self.trustf = keepf / W
        w = 1 / (noise + doubt); Q = np.zeros_like(P); parts = list(self.heard_parts(len(P)))
        for i, (p, k, m) in enumerate(parts):
            if i + 1 == len(parts): m = slice(m.start, N)
            ww = w[m].copy(); a = (self.parts[0].twist - p.twist) * self.dec
            if i: before = parts[i - 1][0]; ww[:(before.L - 1) * before.spr + TAPS[-1]] = 0
            if i + 1 < len(parts): ww[TAPS[0]:] = 0
            back = self.turn[m].conj(); Q[k, :p.M] = search(z[m] * back, Hs[m][:, NEAR] * np.exp(-1j * a * TAPS[NEAR]), ww, table(p.kind), prior[k, :p.M].copy(), *maps(p.M, p.L), p.spr, TAPS[NEAR][0])
        self.heard = np.sum(H * S, 1); self.lastH = H; return Q, (noise, strength, keep)


    def rates(self, z, P, state, cands=(.3, 1., 2.5)):
        """How well each fading rate predicts known runs it was not shown: the path is fitted to every other known run and judged on the runs between, both ways round.
        Returns {rate factor: squared error on the runs left out, in units of the noise}, and the number of samples judged."""
        N = len(z); noise, strength, power = state
        if isinstance(power, tuple): power = np.maximum(np.mean(abs(self.lastH) ** 2, 0), 1e-3 * np.mean(np.sum(abs(self.lastH) ** 2, 1)))
        s = self.believed(P); s = np.r_[s, np.zeros(N + 8)][:N + 8]; S = np.array([moved(s, v)[:N] for v in TAPS]).T; known = abs(s[:N]) ** 2 > .5
        run = np.cumsum(np.diff(np.r_[0, known.astype(int)]) == 1); w0 = known / noise; out = {}
        for f in cands:
            e = 0.
            for a in (0, 1):
                H = fit2(z, S, w0 * (run % 2 == a), power, self.R, f=f); e += float(np.sum((abs(z - np.sum(H * S, 1)) ** 2 * w0)[known & (run % 2 != a)]))
            out[f] = e
        return out, int(known.sum())

    def trusted(self, Q, prior):
        g = np.zeros_like(Q)
        for p, k, _ in self.heard_parts(len(Q)): g[k] = Q[k] ** self.trust.get(p.M, .5) * prior[k]
        return g / g.sum(1, keepdims=True)

    def begin(self, y, n):
        quiet = y - stream.loud(y, stream.FS) if self.notch else y; tuning = self.tune(quiet, n); raw = self.cut(y, n, tuning); z = self.cut(quiet, n, tuning)
        P = self.certain(n); prior = P.copy(); self.stiff = self.stiff0; Q, state = self.listen(z, P, prior, None, False)
        for _ in range(self.kno - 1): Q, state = self.listen(z, P, prior, state, False)      # the same fit again with the noise level and the strengths it found
        if self.adapt:
            e, _ = self.rates(z, P, state, self.cands); f = min(e, key=e.get)
            if f != 1. and e[f] < e[1.] - self.margin:
                self.stiff = f
                for _ in range(2): Q, state = self.listen(z, P, prior, state, False)
            self.chosen.append(self.stiff)
        self.same = self.stiff == 1. and not (self.nda and any(p.M == 2 for p, _, _ in self.heard_parts(n)))      # nothing here differs from `final` but the repeated first fit
        for _ in range(self.pre): Q, state = self.listen(z, self.trusted(Q, prior), prior, state)
        return raw, P, prior, Q, state, self.heard


    def loop(self, y, n, begun=None, may=True):
        """limit/final/modem.py Modem.loop, with two settings for the weak-signal loop: more (path refinements from guesses before its first decode; final: 4) and
        own2 (the refit keeps a 2-phase symbol's own soft bits; final: no symbol's)."""
        if self.more == 4 and not self.own2 and self.damp == .8: return super().loop(y, n, begun, may)
        from gmsk import crc24, known_bits
        code = self.code; raw, P, prior, Q, state, self.heard = begun or self.begin(y, n); P, prior = P.copy(), prior.copy(); k = code.k; ext = None; self.trace = h = []; weak = False; most = self.passes; scale = 1.
        parts = [(p, int((~self.known[s]).sum())) for p, s, _ in self.heard_parts(n)]; d = sum(p.b * m for p, m in parts); lasts = sum(m / p.rate for p, m in parts); slot = code.order[:d]; sign = 1 - 2 * self.flip[:d]; before = np.zeros(d)
        count = lambda x: np.bincount(slot, x, code.N); look = lambda: raw - stream.loud(raw - self.heard, self.R) if self.notch else raw; two = np.concatenate([np.full(p.b * m, p.M == 2) for p, m in parts])

        def soft(scale):
            x = np.clip(self.bits(Q, prior) * sign - before, -40, 40)
            if self.honest:
                for _ in range(2): scale = float(np.clip(scale * max(self.honesty(count(x * scale)), .05) ** self.honest, .3, 1))
                x = x * scale
            return x, scale

        while len(h) < most:
            if h: Q, state = self.listen(look(), P, prior, state)
            x, scale = soft(scale)
            if not h: self.faint = known_bits(x) / lasts < self.weak
            if not h and self.faint and may:
                weak, most = True, max(most, 20)
                for _ in range(self.more): g = Q ** .5 * prior; Q, state = self.listen(look(), g / g.sum(1, keepdims=True), prior, state)
                if self.more: x, scale = soft(scale)
            full, ext = code.soft(count(x), ext, 3); b = np.packbits(full[:k] < 0).tobytes(); h.append((known_bits(x) / k, known_bits(full[:k]) / k, scale))
            if int.from_bytes(b[-3:], "big") == crc24(b[:-3]): return b[:-3]
            if {"as_built": fm.as_built, "off": fm.off, "ladder": fm.WEAK if weak else fm.STRONG}[self.rule](h): return None
            now = np.clip(full[slot], -30, 30); before = np.clip(now - x, -30, 30) * (self.damp if weak else 1.); self.phases(before * sign, prior)
            self.phases((np.where(two, now, before) if self.own2 else before) * sign if weak else now * sign, P)
        return None

    def attempt(self, y, n, begun=None):
        if not self.after: return super().attempt(y, n, begun)
        on = (self.nda, self.kno, self.adapt, self.pre, self.stiff0); self.nda, self.kno, self.adapt, self.pre, self.stiff0 = 0, 1, False, 2, 1.
        try: r = super().attempt(y, n)                        # the try as `final` makes it
        finally: self.nda, self.kno, self.adapt, self.pre, self.stiff0 = on
        h = self.trace
        if r: return r
        begun = self.begin(y, n)
        if not self.same: r = self.loop(y, n, begun)
        self.trace = h; return r                              # what `final` heard decides which tries are skipped, so the tries are final's


def final(size): return Path(size, 40., **FINAL)                     # must equal final.modem:final (01:52)
def final_weak(size): return Path(size, 40., **FINAL_WEAK)           # must equal final.modem:final_weak (= final of 00:57)
def genie(size): return Path(size, 40., genie=True, **FINAL)
def genie_weak(size): return Path(size, 40., genie=True, **FINAL_WEAK)


def var(**k): return lambda size: Path(size, 40., **{**FINAL_WEAK, **k})


VARIANTS = dict(final=final, genie=genie, pre0=var(pre=0), pre6=var(pre=6), pre12=var(pre=12), t1=var(trust={2: 1.}), t1pre6=var(trust={2: 1.}, pre=6), t7pre6=var(trust={2: .7}, pre=6), kno3=var(kno=3), kno3pre0=var(kno=3, pre=0), kno3t1pre6=var(kno=3, trust={2: 1.}, pre=6),
                nda1=var(kno=3, pre=0, nda=1), nda3=var(kno=3, pre=0, nda=3), nda3w1=var(kno=3, pre=0, nda=3, ndaw=1.), nda3w2=var(kno=3, pre=0, nda=3, ndaw=.2), nda6=var(kno=3, pre=0, nda=6),
                l1=var(kno=3, pre=0, nda=3, lags=(0, 1)), l2=var(kno=3, pre=0, nda=3, lags=(0, 1, 2)), l3=var(kno=3, pre=0, nda=3, lags=(0, 1, 2, 3)), l4=var(kno=3, pre=0, nda=3, lags=(0, 1, 2, 3, 4)), l3w1=var(kno=3, pre=0, nda=3, lags=(0, 1, 2, 3), ndaw=1.), l3w2=var(kno=3, pre=0, nda=3, lags=(0, 1, 2, 3), ndaw=.25), l3n6=var(kno=3, pre=0, nda=6, lags=(0, 1, 2, 3)),
                m3=var(kno=3, pre=0, modes=True), m5=var(kno=5, pre=0, modes=True), m8=var(kno=8, pre=0, modes=True), m5p2=var(kno=5, pre=2, modes=True), m5l2=var(kno=5, pre=0, modes=True, nda=2, lags=(0, 1, 2)), kno5pre0=var(kno=5, pre=0), kno8pre0=var(kno=8, pre=0),
                **{f"s{f}": var(kno=3, pre=0, stiff=f) for f in (.15, .3, .6, 1.5, 2.5, 4.)}, **{f"g{f}": var(genie=True, stiff=f) for f in (.3, 2.5)}, final_weak=var(), **{f"sure{k}": var(sure=k) for k in (.5, 1., 1.5, 2., 2.5, 3., 5.)}, **{f"s{k}w{w}": var(sure=k, surew=w) for k in (1., 1.5, 2., 3., 4.) for w in (.15, .3, .5, 1.)})


# tuning variants for airtime runs (bench): all are `final` with changes to the path fit only
NDA = dict(nda=2, lags=(0, 1, 2), ndaw=.5)
def t_kno(size): return Path(size, 40., **{**FINAL_WEAK, "kno": 3})
def t_nda(size): return Path(size, 40., **{**FINAL_WEAK, "kno": 3, **NDA})
def t_nda_p0(size): return Path(size, 40., **{**FINAL_WEAK, "kno": 3, "pre": 0, **NDA})
def t_nda_s03(size): return Path(size, 40., **{**FINAL_WEAK, "kno": 3, "stiff": .3, **NDA})
def t_nda_s25(size): return Path(size, 40., **{**FINAL_WEAK, "kno": 3, "stiff": 2.5, **NDA})
def t_s03(size): return Path(size, 40., **{**FINAL_WEAK, "kno": 3, "stiff": .3})
def t_s25(size): return Path(size, 40., **{**FINAL_WEAK, "kno": 3, "stiff": 2.5})
def t_adapt(size): return Path(size, 40., **{**FINAL_WEAK, "kno": 3, "adapt": True, **NDA})                 # the changes alone
def t_m0(size): return Path(size, 40., **{**FINAL_WEAK, "kno": 3, "pre": 0, "more": 0, "adapt": True, **NDA})      # no refinements from guesses at all
def t_own2(size): return Path(size, 40., **{**FINAL_WEAK, "kno": 3, "adapt": True, "own2": True, **NDA})
def t_m0own2(size): return Path(size, 40., **{**FINAL_WEAK, "kno": 3, "pre": 0, "more": 0, "adapt": True, "own2": True, **NDA})
def t_adapt0(size): return Path(size, 40., **{**FINAL_WEAK, "kno": 3, "adapt": True})                      # fading rate chosen, no squares
CHANGES = dict(kno=3, adapt=True, after=True, **NDA)
def best(size): return Path(size, 40., **FINAL, **CHANGES)           # final's try first, then the changes
def best_weak(size): return Path(size, 40., **FINAL_WEAK, **CHANGES) # the same on final_weak (the runs named iterate.path:best in out/v3.jsonl)
def t_adapt_new(size): return Path(size, 40., **FINAL, kno=3, adapt=True, **NDA)      # the changes alone on the 01:52 final
def t_e60(size): return Path(size, 40., **{**FINAL_WEAK, "kno": 3, "adapt": True, "every": (60,), **NDA})      # known runs every 60 symbols in both parts (8.5% known), with the changes; a different stream
def f_e60(size): return Path(size, 40., **{**FINAL_WEAK, "every": (60,)})                                      # the same stream with final's receiver
