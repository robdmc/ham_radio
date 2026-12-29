"""Snapshot of limit/nonbin/nb.py (track nonbin), 03:21, any message size; taken by limit/final."""
"""A code over 2^p-valued symbols (p = 6: 64 values, p = 8: 256): every code symbol in 2 checks, every check on dc symbols (dc = 3: rate 1/3),
lower rates by "multiplicative repetition": a further copy of a code symbol is the symbol times a nonzero field element, and all copies fold into the symbol's
first likelihood, so decoding runs on the mother graph only. Decoder: belief propagation, check by check (layered), fast Hadamard transform at the checks.

    c = Code(k_bits, p=6, dc=3, coef="opt", mult="greedy", seed=1)
    x = c.encode(u)                       # u: k_bits message bits -> N code symbols
    sym, r = c.stream(T)                  # the endless order: sent unit t is r[t] * x[sym[t]] (p bits, top bit first)
    logl = c.gather(ll, T)                # ll: (T, q) log-likelihood of each sent unit's value -> (N, q) for the code symbols
    hard, iters, ok = c.decode(logl, 100) # ok: every check holds;  c.message(hard) -> the k_bits
"""
import numpy as np, numba as nb

PRIM = {4: 0x13, 6: 0x43, 8: 0x11D, 9: 0x211, 10: 0x409, 12: 0x1053}


def field(p):
    q = 1 << p; exp = np.zeros(2 * q, np.int64); log = np.zeros(q, np.int64); x = 1
    for i in range(q - 1):
        exp[i] = x; log[x] = i; x <<= 1
        if x & q: x ^= PRIM[p]
    a = np.arange(1, q); mul = np.zeros((q, q), np.int64); mul[1:, 1:] = exp[(log[a][:, None] + log[a][None, :]) % (q - 1)]; inv = np.zeros(q, np.int64); inv[1:] = exp[(q - 1 - log[a]) % (q - 1)]
    return mul, inv


def peg(N, M, dc, rng):
    """Symbols are the edges of a graph on the M checks, check m of degree dc (one number) or dc[m]: each new edge joins a least-used check to the farthest check with room."""
    adj = [[] for _ in range(M)]; cap = np.zeros(M, np.int64) + dc; dc = int(cap.min()); deg = dc - cap; ends = np.zeros((N, 2), np.int64)      # deg counts from below zero where a check may take more
    for v in range(N):
        cand = np.flatnonzero(deg == deg.min()); a = int(rng.choice(cand)); dist = np.full(M, -1); dist[a] = 0; front = [a]
        while front:
            new = []
            for x in front:
                for y in adj[x]:
                    if dist[y] < 0: dist[y] = dist[x] + 1; new.append(y)
            front = new
        room = (deg < dc) & (np.arange(M) != a); twin = np.zeros(M)
        for y in adj[a]: twin[y] += 1
        if (room & (twin == 0)).any(): room &= twin == 0     # two symbols on the same two checks only when nothing else has room (graphs with few, large checks)
        if not room.any(): return None
        d = np.where(dist < 0, 10 ** 6, dist).astype(float); score = np.where(room, d * 1000 - twin * 100 - deg * 10 + rng.random(M), -1e9); b = int(np.argmax(score))
        adj[a].append(b); adj[b].append(a); deg[a] += 1; deg[b] += 1; ends[v] = a, b
    return ends if (deg == dc).all() else None


def girth(ends, M):
    """Shortest loop of the check graph (the code's own graph has twice this), and how many checks lie on one."""
    adj = [[] for _ in range(M)]
    for i, (a, b) in enumerate(ends): adj[a].append((b, i)); adj[b].append((a, i))
    best = np.full(M, 10 ** 6)
    for s in range(M):
        dist = {s: 0}; via = {s: -1}; front = [s]; found = 10 ** 6
        while front and found == 10 ** 6:
            new = []
            for x in front:
                for y, e in adj[x]:
                    if e == via[x]: continue
                    if y in dist: found = min(found, dist[x] + dist[y] + 1)
                    else: dist[y] = dist[x] + 1; via[y] = e; new.append(y)
            front = new
        best[s] = found
    return int(best.min()), int((best == best.min()).sum())


@nb.njit(cache=True)
def row_weights(mul, wt, dc):
    """For check rows (1, a, b[, c]): least weight of the row's small code in bits, and how many words have it. dc 3 only (dc 4 by sampling in rows())."""
    q = len(mul); out = np.zeros((q, q, 2), np.int64)
    for a in range(1, q):
        for b in range(a, q):
            best, cnt = 1000, 0
            for x in range(q):
                ax = mul[a, x]
                for y in range(q):
                    if x == 0 and y == 0: continue
                    w = wt[x] + wt[y] + wt[ax ^ mul[b, y]]
                    if w < best: best, cnt = w, 1
                    elif w == best: cnt += 1
            out[a, b] = best, cnt; out[b, a] = best, cnt
    return out


@nb.njit(cache=True)
def rref(H, mul, inv):
    M, N = H.shape; piv = np.full(M, -1); r = 0
    for c in range(N):
        i = r
        while i < M and H[i, c] == 0: i += 1
        if i == M: continue
        if i != r:
            for j in range(N): t = H[i, j]; H[i, j] = H[r, j]; H[r, j] = t
        f = inv[H[r, c]]
        for j in range(N): H[r, j] = mul[f, H[r, j]]
        for i in range(M):
            if i != r and H[i, c]:
                f = H[i, c]
                for j in range(N): H[i, j] ^= mul[f, H[r, j]]
        piv[r] = c; r += 1
        if r == M: break
    return piv, r


@nb.njit(cache=True, fastmath=True)
def fht(a):
    n = len(a); h = 1
    while h < n:
        for i in range(0, n, 2 * h):
            for j in range(i, i + h): x = a[j]; y = a[j + h]; a[j] = x + y; a[j + h] = x - y
        h *= 2


@nb.njit(cache=True, fastmath=True)
def bp(logl, cv, ch, other, mul, iters, c2v):
    """Layered belief propagation. logl (N, q); cv, ch (M, dc): symbol and weight at each place of each check; other (M, dc): the place (m * dc + j) of the symbol's other check.
    c2v (M * dc, q): messages, carried in and out (start at 1/q). Returns hard decisions and the rounds used (0: some check still fails)."""
    N, q = logl.shape; M, dc = cv.shape; P = np.empty((N, q)); F = np.empty((dc, q)); G = np.empty(q); hard = np.zeros(N, np.int64); floor = 1e-13
    for v in range(N):
        top = logl[v].max(); s = 0.
        for a in range(q): P[v, a] = np.exp(logl[v, a] - top); s += P[v, a]
        for a in range(q): P[v, a] = P[v, a] / s + 1e-30
    for it in range(1, iters + 1):
        for m in range(M):
            for j in range(dc):
                v = cv[m, j]; o = other[m, j]; h = ch[m, j]; s = 0.
                for a in range(q): G[a] = P[v, a] * c2v[o, a]; s += G[a]
                for a in range(q): F[j, mul[h, a]] = G[a] / s
                fht(F[j])
            for j in range(dc):
                for a in range(q):
                    t = 1.
                    for i in range(dc):
                        if i != j: t *= F[i, a]
                    G[a] = t
                fht(G); h = ch[m, j]; e = m * dc + j; s = 0.
                for a in range(q):
                    t = G[mul[h, a]]
                    if t < floor: t = floor
                    c2v[e, a] = t; s += t
                for a in range(q): c2v[e, a] /= s
        for m in range(M):                                   # decisions: each symbol from its likelihood and both its checks
            for j in range(dc):
                v = cv[m, j]; o = other[m, j]; e = m * dc + j; best = -1.; arg = 0
                for a in range(q):
                    t = P[v, a] * c2v[o, a] * c2v[e, a]
                    if t > best: best = t; arg = a
                hard[v] = arg
        bad = False
        for m in range(M):
            s = 0
            for j in range(dc): s ^= mul[ch[m, j], hard[cv[m, j]]]
            if s: bad = True; break
        if not bad: return hard, it
    return hard, 0


@nb.njit(cache=True, fastmath=True)
def gather(ll, sym, r, mul, N):
    """ll (T, q): log-likelihood of the value of each sent unit; unit t is r[t] * x[sym[t]]. Returns (N, q) for the code symbols."""
    T, q = ll.shape; out = np.zeros((N, q))
    for t in range(T):
        s, f = sym[t], r[t]
        for a in range(q): out[s, a] += ll[t, mul[f, a]]
    return out


@nb.njit(cache=True, fastmath=True)
def check_ll(logl, cv, ch, mul, s):
    """Log-likelihood (up to a constant) that every check holds, were the symbol likelihoods raised to the power s: the judge of how much the likelihoods over-claim."""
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


@nb.njit(cache=True, fastmath=True)
def spread(post, ll, sym, r, mul, back):
    """What the code and the other copies say of each sent unit: its symbol's posterior less the unit's own evidence, to the power `back`; rows sum to 1."""
    T, q = ll.shape; pr = np.zeros((T, q))
    for t in range(T):
        s, f = sym[t], r[t]; top = -1e300
        for a in range(q): c = mul[f, a]; pr[t, c] = back * (post[s, a] - ll[t, c]); top = max(top, pr[t, c])
        z = 0.
        for c in range(q): pr[t, c] = np.exp(pr[t, c] - top); z += pr[t, c]
        for c in range(q): pr[t, c] = pr[t, c] / z + 1e-30
    return pr


def bit_ll(L, p):
    """Soft bits (log p0/p1, top bit first, p per unit) -> (T, q) log-likelihoods of the unit's value."""
    q = 1 << p; sign = 1 - 2 * ((np.arange(q)[:, None] >> np.arange(p - 1, -1, -1)) & 1); return (L.reshape(-1, p) / 2) @ sign.T


class Code:
    def __init__(self, k, p=6, dc=3, coef="opt", mult="greedy", seed=1, first="random", base=0):
        self.k, self.p, self.dc = k, p, dc; q = self.q = 1 << p; K = self.K = -(-k // p); M = self.M = round(2 * K / (dc - 2)); N = self.N = M * dc // 2; assert 2 * N == M * dc and N - M == K, (K, M, N)
        self.mul, self.inv = field(p); rng = np.random.default_rng(seed); wt = self.wt = np.array([bin(a).count("1") for a in range(q)])
        self.stage = np.zeros(N, np.int64)
        if base:                                             # nested family: grow a graph with checks on `base` symbols (rate 1 - 2 / base), then split every check in two, again and again, until all are on 3;
            M0 = max(2, round(2 * K / (base - 2))); N0 = K + M0; caps = 2 * N0 // M0 + (np.arange(M0) < 2 * N0 % M0); best = None      # each split adds one symbol (the partial sum) and one check. Unsent, the new symbols leave the coarser code.
            for _ in range(12):                              # any message size: about 2K / (base - 2) checks, on base symbols each or one more or fewer, so that they hold K + M0 symbols twice
                e = peg(N0, M0, caps, rng)
                if e is None: continue
                g_, c_ = girth(e, M0)
                if best is None or (g_, -c_) > best[0]: best = (g_, -c_), e
            places = [[] for _ in range(M0)]; nxt = N0; level = 0
            for v, (x, y) in enumerate(best[1]): places[x].append(v); places[y].append(v)
            while max(map(len, places)) > 3:
                level += 1; out = []
                for p_ in places:
                    if len(p_) <= 3: out.append(p_); continue
                    p_ = [p_[i] for i in rng.permutation(len(p_))]; h_ = len(p_) // 2; out.append(p_[:h_] + [nxt]); out.append(p_[h_:] + [nxt]); self.stage[nxt] = level; nxt += 1
                places = out
            assert nxt == N and len(places) == M; ends = np.zeros((N, 2), np.int64); seen = np.zeros(N, np.int64)
            for m_, p_ in enumerate(places):
                for v in p_: ends[v, seen[v]] = m_; seen[v] += 1
            self.girth = girth(ends, M); first = "nested"
        else:
            best = None
            for _ in range(12):                              # the graph: best of a few grown ones (longest shortest loop, fewest checks on one)
                e = peg(N, M, dc, rng)
                if e is None: continue
                g_, c_ = girth(e, M)
                if best is None or (g_, -c_) > best[0]: best = (g_, -c_), e
            self.girth, ends = best; places = [[] for _ in range(M)]
            for v, (x, y) in enumerate(ends): places[x].append(v); places[y].append(v)
        self.cv = np.array(places); at = {}
        for m in range(M):
            for j in range(dc): at.setdefault(int(self.cv[m, j]), []).append(m * dc + j)
        self.ve = np.array([at[v] for v in range(N)]); self.other = np.array([[[e for e in at[int(self.cv[m, j])] if e != m * dc + j][0] for j in range(dc)] for m in range(M)])
        if coef == "opt" and dc == 3:                        # rows whose own small code (2p bits free of 3p) has the greatest least weight, fewest such words
            w = row_weights(self.mul, wt, 3); a, b = np.triu_indices(q, 1); a, b = a[a > 0], b[a > 0]; key = w[a, b, 0] * 10 ** 6 - w[a, b, 1]; top = np.argsort(-key)[:max(8, int((key == key.max()).sum()))]; self.rows = (int(w[a[top[0]], b[top[0]], 0]), int(w[a[top[0]], b[top[0]], 1]), len(top))
            pick = rng.choice(top, M); rows = np.stack([np.ones(M, np.int64), a[pick], b[pick]], 1); self.ch = np.array([rng.permutation(x) for x in rows]); self.ch = self.mul[rng.integers(1, q, M)[:, None], self.ch]
        else: self.ch = rng.integers(1, q, (M, dc))
        H = np.zeros((M, N), np.int64); H[np.arange(M)[:, None], self.cv] = self.ch; self.H = H.copy(); cols = rng.permutation(N); piv, rank = rref(H := H[:, cols], self.mul, self.inv); assert rank == M, rank
        self.par = cols[piv]; free = np.setdiff1d(np.arange(N), piv); self.info = cols[free]; self.G = H[:, free]            # parity = G * info
        self.first, self.mult, self.rng_seed = first, mult, seed; self._stream = None

    def symbols(self, u):
        b = np.zeros(self.K * self.p, np.int64); b[:self.k] = u; return b.reshape(self.K, self.p) @ (1 << np.arange(self.p - 1, -1, -1))

    def encode(self, u):
        s = self.symbols(u); x = np.zeros(self.N, np.int64); x[self.info] = s; x[self.par] = np.bitwise_xor.reduce(self.mul[self.G, s[None, :]], axis=1); return x

    def message(self, hard):
        s = hard[self.info]; return ((s[:, None] >> np.arange(self.p - 1, -1, -1)) & 1).ravel()[:self.k]

    def check(self, x): return not np.bitwise_xor.reduce(self.mul[self.ch, x[self.cv]], axis=1).any()

    def stream(self, T):
        """Pass 0: every code symbol once (first="random": any order; "info": message symbols first). Later passes: every symbol again in a new order, times a field
        element: mult="random" any but 0, "greedy" the one that leaves the symbol's copies, read as a small binary code, with the greatest least weight."""
        if self._stream is None or len(self._stream[0]) < T:
            rng = np.random.default_rng(self.rng_seed + 77); N, q = self.N, self.q; passes = -(-T // N) + 1; W = self.wt[self.mul]; prof = np.tile(self.wt, (N, 1)).astype(float)      # W[f, a]: weight of f * a in bits
            syms = [rng.permutation(N) if self.first == "random" else np.concatenate([rng.permutation(np.flatnonzero(self.stage == l)) for l in range(self.stage.max() + 1)]) if self.first == "nested" else np.r_[rng.permutation(self.info), rng.permutation(self.par)]]; rs = [np.ones(N, np.int64)]
            for t in range(1, passes):
                order = rng.permutation(N)
                if self.mult == "random": f = rng.integers(1, q, N)
                elif self.mult == "plain": f = np.ones(N, np.int64)
                else:
                    f = np.zeros(N, np.int64)
                    step = max(1, (1 << 17) // q ** 2 * 32 // 32 or 1)
                    for a in range(0, N, step): tot = prof[a:a + step, None, 1:] + W[None, 1:, 1:]; low = tot.min(2); key = low * 1000 - (tot == low[:, :, None]).sum(2) + rng.random(low.shape); f[a:a + step] = 1 + np.argmax(key, 1)
                prof += W[f]; syms.append(order); rs.append(f[order])
            self._stream = np.concatenate(syms), np.concatenate(rs)
        return self._stream[0][:T], self._stream[1][:T]

    def send_bits(self, x, T):
        sym, r = self.stream(T); c = self.mul[r, x[sym]]; return ((c[:, None] >> np.arange(self.p - 1, -1, -1)) & 1).ravel()

    def gather(self, ll, T):
        sym, r = self.stream(T); return gather(np.ascontiguousarray(ll[:T]), sym, r, self.mul, self.N)

    def decode(self, logl, iters=100, c2v=None):
        if c2v is None: c2v = np.full((self.M * self.dc, self.q), 1. / self.q)
        hard, it = bp(logl, self.cv, self.ch, self.other, self.mul, iters, c2v); return hard, it, it > 0
