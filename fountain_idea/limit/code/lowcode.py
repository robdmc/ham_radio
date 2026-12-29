"""The project's turbo code with real parity below rate 1/5 instead of repeats, and the receiver as a trace: what every pass of every try saw.

Code: the first 5k coded bits go out in exactly the order of gmsk.Code (variants c*: same order, 16-state encoders); what follows is new parity (more generators per encoder,
or a third encoder with its own shuffle), then repeats. VARIANTS names the constructions.
An 'e' at the end of a variant (nowe, g11e): parity in an evenly spread order instead of a random one; only the first k + k/12 bits then stay as in gmsk.Code.
Cpm: cpm.Cpm with any such code (variant=...), and a give-up rule that can be swapped (rule=...; see rules.py) .
"""
import os, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "explore"))
import numba as nb, numpy as np
import cpm, gmsk, pad
from cpm import FS, KINDS, known_bits, loud
from gmsk import crc24, lse


def trellis(polys, back=0o13, mem=3):
    """Recursive encoder with 2^mem states, feedback and outputs in octal (top bit: the newest). With 3, 13 and 15, 17 it is gmsk._trellis."""
    J, S = len(polys), 1 << mem; nxt, out = np.zeros((S, 2), np.int64), np.zeros((S, 2, J), np.int64); odd = lambda v: bin(v).count("1") & 1
    for s in range(S):
        for u in (0, 1): f = u ^ odd(back & s); r = f << mem | s; out[s, u] = [odd(p & r) for p in polys]; nxt[s, u] = r >> 1
    return nxt, out


@nb.njit(cache=True)
def encode(u, nxt, out):
    J = out.shape[2]; s = 0; p = np.zeros((J, len(u)), np.int64)
    for i in range(len(u)): p[:, i] = out[s, u[i]]; s = nxt[s, u[i]]
    return p


@nb.njit(cache=True, fastmath=True)
def siso(lu, lp, nxt, out):
    """gmsk.siso for any number of parity streams."""
    n = len(lu); J = lp.shape[0]; S = len(nxt); A = np.full((n + 1, S), -1e9); A[0, 0] = 0; B = np.zeros(S); C = np.zeros(S); L = np.zeros((1 + J, n)); m = np.zeros((1 + J, 2)); G = np.zeros((S, 2))
    for i in range(n):
        for s in range(S):
            if A[i, s] < -1e8: continue
            for u in range(2):
                g = A[i, s] + (.5 - u) * lu[i]
                for j in range(J): g += (.5 - out[s, u, j]) * lp[j, i]
                t = nxt[s, u]; A[i + 1, t] = lse(A[i + 1, t], g)
        A[i + 1] -= A[i + 1].max()
    for i in range(n - 1, -1, -1):
        m[:] = -1e9; C[:] = -1e9
        for s in range(S):
            for u in range(2):
                g = B[nxt[s, u]] + (.5 - u) * lu[i]
                for j in range(J): g += (.5 - out[s, u, j]) * lp[j, i]
                C[s] = lse(C[s], g); g += A[i, s]; m[0, u] = lse(m[0, u], g)
                for j in range(J): b = out[s, u, j]; m[1 + j, b] = lse(m[1 + j, b], g)
        B[:] = C - C.max()
        for j in range(1 + J): L[j, i] = m[j, 0] - m[j, 1]
    return L


# generators of each encoder; the first two encoders must start 15, 17
VARIANTS = {"now": [(0o15, 0o17)] * 2, "g7": [(0o15, 0o17, 0o11)] * 2, "g9": [(0o15, 0o17, 0o11, 0o7)] * 2, "g11": [(0o15, 0o17, 0o11, 0o7, 0o5)] * 2,
            "c5": [(0o33, 0o37)] * 2, "c7": [(0o33, 0o37, 0o25)] * 2, "c9": [(0o33, 0o37, 0o25, 0o31)] * 2, "c11": [(0o33, 0o37, 0o25, 0o31, 0o27)] * 2,      # 16 states, feedback 23, as in the deep-space standard
            "t7": [(0o15, 0o17)] * 3, "t10": [(0o15, 0o17, 0o11)] * 3, "t13": [(0o15, 0o17, 0o11, 0o7)] * 3}


class Code(gmsk.Code):
    damp = 1.                                                # what one encoder's half tells the other is scaled by this

    def __init__(self, k, n, variant="now"):
        super().__init__(k, max(n, 5 * k)); base = self.order[:5 * k]; variant, _, tail = variant.partition("/"); even = variant[-1] == "e"; variant = variant.rstrip("e"); self.sets = VARIANTS[variant]; self.tr = [trellis(p, 0o23, 4) if variant[0] == "c" else trellis(p) for p in self.sets]; rng = np.random.default_rng(k + 1)
        self.perms = [np.arange(k), self.perm] + [self.spread(rng, k, int(np.sqrt(k / 2))) for _ in self.sets[2:]]
        # numbering of coded bits: 0..5k-1 as in gmsk.Code, then the extra streams, third generator of each encoder first
        self.at = [[k * (1 + 2 * c + j) for j in range(2)] if c < 2 else [] for c in range(len(self.sets))]; top = 5 * k; o = [base]
        for j in range(max(map(len, self.sets))):
            new = []
            for c, s in enumerate(self.sets):
                if j < len(s) and not (c < 2 and j < 2): self.at[c].append(top); new.append(np.arange(top, top + k)); top += k
            if new: o.append(rng.permutation(np.concatenate(new)))
        self.N = top
        if even:                                             # each group in an order that covers every encoder's path evenly at any length, neighbours far apart in time
            gold = lambda s: np.argsort((np.arange(k) * .6180339887498949 + s) % 1); pair = lambda i: np.array([a[i] + gold(.31 * c) for c, a in enumerate(self.at) if i < len(a)]).T.ravel()
            first = base[:np.flatnonzero(np.cumsum(base < k) == k)[0] + 1]; done = np.zeros(top, bool); done[first] = True; o = [first]
            for i in range(max(map(len, self.sets))): g = pair(i); o.append(g[~done[g]]); done[g] = True
            again = np.concatenate([gold(.17)] + [pair(i) for i in range(max(map(len, self.sets)))]).reshape(-1, k).T.ravel()
        o = np.concatenate(o)
        if variant == "now" and not even: o = self.order
        if tail in ("w1", "w3"):                             # after 5k: every third sent bit, the one Gray labels leave unreadable at first, repeats message bits only (w1) or message and first generators (w3); the other two repeat everything
            m = (n - 5 * k) // 3 + 3; reps = lambda pool, m: np.concatenate([rng.permutation(pool) for _ in range(m // len(pool) + 1)])[:m]; lead = self.order[:5 * k + (-5 * k) % 3]; q = np.empty((m, 3), np.int64)
            q[:, :2] = reps(np.arange(top), 2 * m).reshape(-1, 2); q[:, 2] = reps(np.arange(k) if tail == "w1" else np.r_[np.arange(2 * k), np.arange(3 * k, 4 * k)], m); o = np.r_[lead, q.ravel()]; pool = np.arange(top)
        elif tail:                                             # what repeats once the first 5k bits are out: message bits only (/1), and first generators (/3); /only3: never send the second ones
            pool = np.arange(k) if tail == "1" else np.r_[np.arange(2 * k), np.arange(3 * k, 4 * k)]; o = self.order[:3 * k if tail == "only3" else 5 * k]
        else: pool = np.arange(top)
        while len(o) < n: o = np.r_[o, rng.permutation(pool)]
        self.order = o[:n]

    def coded(self, u):
        c = np.zeros(self.N, np.int64); c[:self.k] = u
        for p, t, at in zip(self.perms, self.tr, self.at):
            for a, x in zip(at, encode(u[p], *t)): c[a:a + self.k] = x
        return c

    def send(self, u): return self.coded(u)[self.order]

    def parity(self, L, c): return np.array([L[a:a + self.k] for a in self.at[c]])

    def soft(self, L, state, rounds):
        k = self.k; C = len(self.sets); e = np.zeros((C, k)) if state is None or np.ndim(state) < 2 else state.copy(); full = np.zeros(self.N)
        for _ in range(rounds):
            for c in range(C):
                p = self.perms[c]; x = L[:k] + self.damp * (e.sum(0) - e[c]); a = siso(x[p], self.parity(L, c), *self.tr[c]); t = np.empty(k); t[p] = a[0]; e[c] = t - x
                for q, b in zip(self.at[c], a[1:]): full[q:q + k] = b
        full[:k] = t; return full, e

    def halves(self, L):
        k = self.k; u = L[:k]; r = [u]
        for c in range(2): p = self.perms[c]; t = np.empty(k); t[p] = siso(u[p], self.parity(L, c), *self.tr[c])[0]; r.append(t - u)
        return r


def make(k, n, variant):
    """variant: a name from VARIANTS (with or without e), or split:SHARE:SLOT:VARIANT (split.py)."""
    if not variant.startswith("split"): return Code(k, n, variant)
    import split; _, share, slot, inner = variant.split(":"); return split.Split(k, n, float(share), int(slot), inner)


class Cpm(cpm.Cpm):
    """rule(history) -> True to give the try up. history: one (hx, hf, scale) per pass so far, hx and hf in shares of the message. None: never (bar the loops).
    damp: scales what the encoders' halves tell each other; back: scales what the decoder tells the search; cold: 1 starts the decoder afresh at every pass; rounds: of the turbo decoder per pass.
    skip: after a try that heard too little, pass over the tries before the time at which what was heard, growing as time ^ skip, could be enough (0: try every step). self.effort: listens x seconds spent.
    weakfix: the weak-signal loop of limit/iterate/fixed.py:auto, when the first soft bits claim less than this each (.33): four more path refinements, then up to 20 passes, the path refitted from outside evidence only, feedback x 0.8."""
    def __init__(self, size=128, longest=40., kind="8hs2", variant="now", rule=None, loops=10, step=1.05, rounds=3, damp=1., back=1., cold=0, skip=0., weakfix=0., **kw):
        kw.setdefault("padding", False); super().__init__(size, longest, kind=kind, **kw); self.code = make(8 * size + 24, self.b * len(self.data), variant); self.weakfix = weakfix; self.skip = skip; self.rule, self.loops, self.step, self.rounds, self.back, self.cold = rule, int(loops), step, int(rounds), back, cold; self.code.damp = damp

    def tries(self):
        t = self.first
        while t < self.seconds and not self.fixed: yield round(t * self.rate) / self.rate; t *= self.step
        yield self.seconds

    def receive(self, y, since=0.):
        y = self.front(y); wait = 0.; self.effort = 0.
        for t in self.tries():
            if t <= since or t < wait: continue
            end = int((.25 + t + .014) * FS) - 120
            if end + 120 > len(y): return None
            r = self.attempt(y[:end], round(t * self.rate)); h = self.trace; self.effort += (2 + len(h)) * t
            if r: return r, t
            if self.skip and len(h) <= 3: wait = t * max(1, {1: .45, 3: .85}.get(len(h), 0) / max(h[-1][0], .02)) ** (1 / self.skip) * .999      # the bars of rules.new

    def attempt(self, y, n, loops=None, begun=None):
        code = self.code; raw, P, prior, Q, state, self.heard = begun or self.begin(y, n); P, prior = P.copy(), prior.copy(); known = self.known[:n]; d = int((~known).sum()); slot = code.order[:d * self.b].reshape(d, self.b); sign = 1 - 2 * self.flip[:d]; k = code.k; ext, before = None, np.zeros(slot.shape)
        count = lambda x: np.bincount(slot.ravel(), x.ravel(), code.N); scale = 1.; self.trace = tr = []
        assert not self.padding
        most, weak, look = loops or self.loops, False, lambda: raw - loud(raw - self.heard, self.R) if self.notch else raw; loop = 0
        def heard(scale):
            x = np.clip(self.bits(Q[~known], prior[~known]) * sign - before, -40, 40)
            if self.honest:
                for _ in range(2): scale = float(np.clip(scale * max(self.honesty(count(x * scale)), .05) ** self.honest, .3, 1))
                x = x * scale
            return x, scale
        while loop < most:
            if loop: Q, state = self.listen(look(), P, prior, state)
            x, scale = heard(scale)
            if loop == 0 and known_bits(x) / x.size < self.weakfix:
                weak, most = True, 20
                for _ in range(4): g = Q ** .5 * prior; Q, state = self.listen(look(), g / g.sum(1, keepdims=True), prior, state)
                x, scale = heard(scale)
            full, ext = code.soft(count(x), None if self.cold else ext, self.rounds); b = np.packbits(full[:k] < 0).tobytes(); tr.append((known_bits(x) / k, known_bits(full[:k]) / k, scale))
            if int.from_bytes(b[-3:], "big") == crc24(b[:-3]): return b[:-3]
            if self.rule and self.rule(tr): return None
            back = .8 if weak else self.back; now = np.clip(full[slot], -30, 30); before = np.clip(now - x, -30, 30) * back; P[~known] = self.phases((before if weak else x + before if back != 1 else now) * sign); prior[~known] = self.phases(before * sign); loop += 1
        return None

    def receive_on(self, y, since=0., passes=3, fresh=0, most=16):
        """As receive, but each try carries on from what the last one believed instead of starting afresh: `passes` looks per try, and up to `most` while beliefs keep rising.
        fresh: every so many tries start anew (0: never). Leaves the number of listens x seconds in self.work."""
        y = self.front(y); code = self.code; k = code.k; carry = None; self.work = 0.; count = 0
        for t in self.tries():
            if t <= since: continue
            end = int((.25 + t + .014) * FS) - 120
            if end + 120 > len(y): return None
            n = round(t * self.rate); known = self.known[:n]; d = int((~known).sum()); slot = code.order[:d * self.b].reshape(d, self.b); sign = 1 - 2 * self.flip[:d]; count += 1; cold = carry is None or fresh and count % fresh == 0
            if cold: raw, P, prior, Q, state, self.heard = self.begin(y[:end], n); P, prior = P.copy(), prior.copy(); before = np.zeros(slot.shape); ext = None; scale = 1.; self.work += 2 * t
            else:
                x, full, ext, scale, state, tuning = carry; x = np.r_[x, np.zeros((d - len(x), self.b))]; now = np.clip(full[slot], -30, 30); before = np.clip(now - x, -30, 30); P = np.where(known[:, None], np.eye(self.M)[self.v[:n]], 1 / self.M); prior = P.copy(); prior[~known] = self.phases(before * sign); P[~known] = self.phases(now * sign)
                tuning = self.tune(y[:end], n); raw = self.cut(y[:end], n, tuning); N = len(raw); state = tuple(np.r_[v, np.full(max(0, N - len(v)), v[-50:].mean())][:N] for v in state[:2]) + (state[2],); self.heard = np.r_[self.heard, np.zeros(N)][:N]
            hf = [];
            for loop in range(most):
                if loop or not cold: Q, state = self.listen(raw - loud(raw - self.heard, self.R) if self.notch and len(self.heard) == len(raw) and loop else raw, P, prior, state)
                self.work += t; x = np.clip(self.bits(Q[~known], prior[~known]) * sign - before, -40, 40); tally = lambda x: np.bincount(slot.ravel(), x.ravel(), code.N)
                for _ in range(2): scale = float(np.clip(scale * max(self.honesty(tally(x * scale)), .05) ** self.honest, .3, 1))
                x = x * scale; full, ext = code.soft(tally(x), ext, self.rounds); b = np.packbits(full[:k] < 0).tobytes(); hf.append(known_bits(full[:k]) / k)
                if int.from_bytes(b[-3:], "big") == crc24(b[:-3]): return b[:-3], t
                now = np.clip(full[slot], -30, 30); before = np.clip(now - x, -30, 30); prior[~known] = self.phases(before * sign); P[~known] = self.phases(now * sign)
                if loop + 1 >= passes and hf[-1] < .85: break
            carry = x, full, ext, scale, state, None
