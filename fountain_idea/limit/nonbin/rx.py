"""The code over 2^p-valued symbols in the real receiver (a copy of the loop of limit/code/lowcode.py:Cpm.attempt; nothing outside limit/ is changed).
A field symbol is g consecutive data symbols of the signal (g = 2 for 8 phases and 64 values), each naming an absolute phase, top digit first, plus a known
pseudo-random turn per symbol (so an empty message is not a steady tone). The search is used exactly as it is: it takes priors on single symbols and returns
likelihoods of single symbols; a group's likelihood is the product over its symbols, and what the code says of a group goes back as the per-symbol marginals.
No soft bit is ever formed. The 24-bit checksum is still the judge.
  scale: the likelihoods are raised to the power that makes the code's checks most likely (the receiver's `honest` scaling, done with the checks instead of the turbo halves).
  weak: when the first look claims less than this per bit, the weak-signal loop of limit/iterate: four more path refinements, up to 20 passes, the path refitted
        from what the code says only, feedback to the power 0.8."""
import sys
from pathlib import Path
here = Path(__file__).resolve().parent; sys.path[:0] = [str(here), str(here.parent / "code"), str(here.parents[1] / "explore")]
import numpy as np, numba
import lowcode as lc, nb, sim2
from cpm import loud
from gmsk import crc24
fht = nb.fht


@numba.njit(cache=True, fastmath=True)
def check_ll(logl, cv, ch, mul, s):
    """Log-likelihood (up to a constant) that every check holds, were the symbol likelihoods raised to the power s."""
    N, q = logl.shape; M, dc = cv.shape; F = np.empty((dc, q)); tot = 0.
    for m in range(M):
        for j in range(dc):
            v = cv[m, j]; h = ch[m, j]; top = logl[v].max(); z = 0.
            for a in range(q): t = np.exp(s * (logl[v, a] - top)); F[j, mul[h, a]] = t; z += t
            for a in range(q): F[j, a] /= z
            fht(F[j])
        acc = 0.
        for a in range(q):
            t = 1.
            for j in range(dc): t *= F[j, a]
            acc += t
        tot += np.log(max(acc, 1e-300))
    return tot


GRID = np.arange(.3, 1.01, .1)


class NbCpm(lc.Cpm):
    def __init__(self, size=128, longest=40., kind="8hs2", g=2, rounds=4, weak=.25, scale=True, weakmost=20, weakback=.8, base=0, **kw):
        super().__init__(size, longest, kind=kind, **kw); self.g = g; self.nb = nb.Code(8 * size + 24, g * self.b, base=base); self.nbrounds, self.weak, self.scaling, self.weakmost, self.weakback = rounds, weak, scale, weakmost, weakback
        d = len(self.data); self.T = d // g; self.sym, self.mulr = self.nb.stream(self.T); self.off = np.random.default_rng(11).integers(0, self.M, d); self.pw = self.M ** np.arange(g - 1, -1, -1)

    def symbols(self, body):
        u = np.unpackbits(np.frombuffer(body + crc24(body).to_bytes(3, "big"), np.uint8)).astype(np.int64); code = self.nb; c = code.mul[self.mulr, code.encode(u)[self.sym]]
        dig = ((c[:, None] // self.pw) % self.M).ravel(); v = self.v.copy(); v[self.data[:len(dig)]] = (dig + self.off[:len(dig)]) % self.M; return v

    def attempt(self, y, n, loops=None, begun=None):
        code = self.nb; raw, P, prior, Q, state, self.heard = begun or self.begin(y, n); P, prior = P.copy(), prior.copy(); known = self.known[:n]; M, g, q = self.M, self.g, code.q
        d = int((~known).sum()); T = d // g; idx = np.flatnonzero(~known)[:T * g]; sym, r = self.sym[:T], self.mulr[:T]; rows = np.arange(T * g)[:, None]; roll = (np.arange(M)[None, :] + self.off[:T * g, None]) % M
        c2v = np.full((code.M * code.dc, q), 1. / q); self.trace = tr = []; most, weak = loops or self.loops, False; look = lambda: raw - loud(raw - self.heard, self.R) if self.notch else raw; shape = (T,) + (M,) * g; loop = 0
        def likelihood():
            le = np.log(Q[idx] + 1e-30)[rows, roll].reshape(T, g, M); ll = np.zeros(shape)
            for j in range(g): ll = ll + le[:, j].reshape((T,) + (1,) * j + (M,) + (1,) * (g - 1 - j))
            ll = ll.reshape(T, q); w = np.exp(ll - ll.max(1, keepdims=True)); w /= w.sum(1, keepdims=True); return ll, 1 + np.mean(np.sum(w * np.log2(w + 1e-300), 1)) / np.log2(q)
        def scaled():
            ll, claim = likelihood(); tot = code.gather(ll, T); s = 1.
            if self.scaling: s = float(GRID[np.argmax([check_ll(tot, code.cv, code.ch, code.mul, a) for a in GRID])]); ll = ll * s; tot = tot * s; w = np.exp(ll - ll.max(1, keepdims=True)); w /= w.sum(1, keepdims=True); claim = 1 + np.mean(np.sum(w * np.log2(w + 1e-300), 1)) / np.log2(q)
            return ll, tot, claim, s
        while loop < most:
            if loop: Q, state = self.listen(look(), P, prior, state)
            ll, tot, claim, s = scaled()
            if loop == 0 and claim < self.weak:
                weak, most = True, self.weakmost
                for _ in range(4): h = Q ** .5 * prior; Q, state = self.listen(look(), h / h.sum(1, keepdims=True), prior, state)
                ll, tot, claim, s = scaled()
            hard, it, ok = code.decode(tot, self.nbrounds, c2v); tr.append((claim, float(ok), s, float(np.mean(hard == self.truth)) if getattr(self, "truth", None) is not None else -1.))
            if ok:
                b = np.packbits(code.message(hard)).tobytes()
                if int.from_bytes(b[-3:], "big") == crc24(b[:-3]): return b[:-3]
            post = tot + np.log(c2v[code.ve[:, 0]]) + np.log(c2v[code.ve[:, 1]]); pg = sim2.spread(post, ll, sym, r, code.mul, self.weakback if weak else 1.).reshape(shape)
            marg = np.stack([pg.sum(tuple(a for a in range(1, g + 1) if a != j + 1)) for j in range(g)], 1).reshape(T * g, M); pri = np.empty_like(marg); pri[rows, roll] = marg; pri /= pri.sum(1, keepdims=True)
            prior[idx] = pri; both = pri * Q[idx] + 1e-30; P[idx] = pri if weak else both / both.sum(1, keepdims=True); loop += 1
        return None
