"""Snapshot of the turbo code of limit/code/lowcode.py: the project's code, its first 5k sent bits unchanged, with more generators per encoder below rate 1/5."""
import numba as nb, numpy as np
import gmsk
from gmsk import lse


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
