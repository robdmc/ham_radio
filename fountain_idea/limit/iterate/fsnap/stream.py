"""Snapshot of limit/splice/cpms.py (track splice; see limit/splice/CHANGES.md), taken by limit/final so that later edits there cannot move the results here."""
"""Constant-power modem with several gliding tones, read by phase: the general form of gmsk.py, with the same endless code.

Signal: M tones 1/M of a symbol rate apart; the frequency glides between them by a smooth pulse. A symbol does not name a tone. It
names one of M phases, and the tone is whatever carries the phase there, so one wrong symbol does not spoil the next.
Default: 8 tones, 267 symbols/s, 3 bits each, pulse a half sine over two symbols; 500 Hz wide by the 26 dB rule.
Receiver: as gmsk.py, except that soft bits come from a search over all recent phase histories (512 per symbol). Echoes within
about a symbol are part of that search; later ones are subtracted using what the decoder already believes.
Three things more, kept in step with the Rust receiver (native/rx/src/recv.rs): soft bits that claim too much are scaled down before
decoding (honest), padding is treated as known bits (pad.py), and a try that is getting nowhere is given up early (thrifty).
"""
from functools import lru_cache
import numba as nb, numpy as np
from scipy.ndimage import median_filter
from scipy.signal import firwin
import gmsk, pad
from gmsk import Code, crc24, fit_path, known_bits, smooth

FS = 8000
KINDS = {"8hs2": (8, 30, 10, lambda t: np.where(abs(t) < 1, np.cos(np.pi * t / 2), 0), 2),        # tones, samples per symbol at 8 kHz, thinning, pulse, its length in symbols
         "4rc4": (4, 22, 11, lambda t: np.where(abs(t) < 2, 1 + np.cos(np.pi * t / 2), 0), 4),
         "4hs2": (4, 24, 8, lambda t: np.where(abs(t) < 1, np.cos(np.pi * t / 2), 0), 2)}
KINDS["2rc3"] = (2, 20, 10, lambda t: np.where(abs(t) < 1.5, 1 + np.cos(2 * np.pi * t / 3), 0), 3)                                          # SPLICE: 2 phases, 400 symbols/s, 481 Hz
KINDS["16hs2"] = (16, 30, 10, KINDS["8hs2"][3], 2)            # SPLICE
ALIKE = {16: (0, 6, 2, 2, 2), 8: (0, 3, 1, 1, 1), 2: (0, 1, 1, 0, 1)}      # SPLICE: the known run in each alphabet
TAPS = np.arange(-2, 3); NEAR = slice(0, 5)                  # echo copies fitted, in receiver samples either side of the middle; those inside the search (the rest are subtracted)


@lru_cache
def area(kind):
    """How much of a symbol's phase step is done, n samples after it starts."""
    M, sps, dec, f, L = KINDS[kind]; g = f((np.arange(L * sps) + .5) / sps - L / 2); return np.cumsum(g / g.sum())


def wave(kind, v):
    """Phases v (0..M-1) -> constant-power baseband at 8 kHz; symbol k's glide starts at sample k * sps."""
    M, sps, *_ = KINDS[kind]; a = 2 * ((v - np.r_[0, v[:-1]]) % M) - (M - 1); x = np.zeros((len(v) + 1) * sps); x[:len(v) * sps:sps] = a; g = np.diff(np.r_[0, area(kind)])
    return np.exp(1j * np.pi / M * np.cumsum(np.convolve(x, g)[:len(x)]))


def spliced(parts, vs):
    """SPLICE. Parts one after another on one running phase. parts: Part objects; vs: phases of each. A part's phases count from the phase the one before ends on."""
    end = max(p.at + (len(v) + p.L) * p.sps for p, v in zip(parts, vs)); f = np.zeros(end + 1)
    for p, v in zip(parts, vs):
        a = 2 * ((v - np.r_[0, v[:-1]]) % p.M) - (p.M - 1); x = np.zeros(len(v) * p.sps); x[::p.sps] = a; g = np.convolve(x, np.diff(np.r_[0, area(p.kind)])) * np.pi / p.M; f[p.at:p.at + len(g)] += g
    return np.exp(1j * np.cumsum(f))


class Part:
    """SPLICE. A stretch of the stream in one alphabet. at: first audio sample; k0: index of its first symbol in the whole stream; n: symbols."""
    def __init__(self, kind, at, k0, n):
        self.kind, self.at, self.k0, self.n = kind, at, k0, n; self.M, self.sps, self.dec, _, self.L = KINDS[kind]; self.spr = self.sps // self.dec; self.b = self.M.bit_length() - 1; self.rate = FS / self.sps; self.m0 = at // self.dec
        gray = np.arange(self.M) ^ np.arange(self.M) >> 1; self.place = np.argsort(gray); self.bit = (gray[:, None] >> np.arange(self.b - 1, -1, -1)) & 1; self.twist = np.pi * (self.M - 1) / self.M / self.sps


@lru_cache
def table(kind):
    """Receiver samples of the signal for every history of L + 1 phases, oldest first, oldest = 0 (others by rotation): histories x samples,
    from EDGE before the newest symbol's interval to EDGE after it. Symbols outside the history are taken at their mean. Untwisted."""
    M, sps, dec, _, L = KINDS[kind]; q = area(kind); done = lambda n: np.where(n < 0, 0, np.where(n >= len(q), 1, q[np.clip(n, 0, len(q) - 1)])); K = M ** L
    v = np.concatenate([np.zeros((1, K), int), np.array(np.unravel_index(np.arange(K), (M,) * L))]); a = 2 * (np.diff(v, axis=0) % M) - (M - 1); e = EDGE * dec; n = np.arange(-e, sps + e, dec) + dec // 2
    return np.exp(1j * np.pi / M * (sum(a[L - 1 - j][:, None] * done(n + j * sps) for j in range(L)) + (M - 1) * n / sps))


EDGE = 4
REACH = .15                                                  # seconds either side over which a path is taken to hold still, for judging the fit


@lru_cache
def maps(M, L):
    """History (oldest phase r, the others relative to it i) -> state before and after: the L phases in play, oldest first, base M."""
    K = M ** L; rel = np.array(np.unravel_index(np.arange(K), (M,) * L)); old, new = np.zeros((M, K), np.int64), np.zeros((M, K), np.int64); base = M ** np.arange(L - 1, -1, -1)
    for r in range(M): v = np.concatenate([np.full((1, K), r), (rel + r) % M]); old[r], new[r] = base @ v[:-1], base @ v[1:]
    return old, new


@nb.njit(cache=True, fastmath=True)
def search(y, H, w, X, prior, old, new, spr, d0):
    """Probabilities of each symbol's phase, its own prior left out, from all histories forwards and backwards.
    y: samples, late echoes removed; H: samples x near copies, the first d0 samples from nominal; w: 1 / noise; prior: symbols x M."""
    n, M = prior.shape; K = X.shape[0]; D = H.shape[1]; G = np.empty((n, M, K), np.float32); A = np.zeros((n + 1, K)); A[0] = 1 / K; B = np.full(K, 1. / K); C = np.zeros(K); out = np.zeros((n, M)); rot = np.exp(-2j * np.pi * np.arange(M) / M)
    c = np.zeros(K, np.complex128); e = np.zeros(K)
    for k in range(n):
        c[:] = 0; e[:] = 0; top = -1e300
        for j in range(spr):
            m = k * spr + j
            if m >= len(y): continue
            for i in range(K):
                s = 0j
                for d in range(D): s += H[m, d] * X[i, j - d - d0 + EDGE]
                c[i] += w[m] * y[m] * s.conjugate(); e[i] += w[m] * (s.real ** 2 + s.imag ** 2)
        for r in range(M):
            for i in range(K): g = 2 * (c[i] * rot[r]).real - e[i]; G[k, r, i] = g; top = max(top, g)
        for r in range(M):
            for i in range(K): g = G[k, r, i] - top; G[k, r, i] = np.exp(g) if g > -70 else 0.; t = new[r, i]; A[k + 1, t] += A[k, old[r, i]] * G[k, r, i] * prior[k, t % M]
        A[k + 1] /= A[k + 1].sum() + 1e-300; A[k + 1] += 1e-25
    for k in range(n - 1, -1, -1):
        C[:] = 0
        for r in range(M):
            for i in range(K): t = new[r, i]; g = G[k, r, i] * B[t]; out[k, t % M] += A[k, old[r, i]] * g; C[old[r, i]] += g * prior[k, t % M]
        out[k] /= out[k].sum() + 1e-300; B[:] = C / (C.sum() + 1e-300) + 1e-25
    return out


@nb.njit(cache=True, fastmath=True)
def believed(P, X, L, spr):
    """Average signal given independent phase probabilities P: samples in each symbol's interval."""
    n, M = P.shape; K = X.shape[0]; out = np.zeros(n * spr, np.complex128); W = np.zeros((L + 1, K)); acc = np.zeros(spr, np.complex128); W = np.zeros(K); V = np.zeros(K); flat = np.full(M, 1. / M)
    for k in range(n):
        for r in range(M):
            W[0] = (P[k - L] if k >= L else flat)[r]; size = 1
            if W[0] < 1e-6: continue
            for j in range(1, L + 1):
                q = P[k - L + j] if k - L + j >= 0 else flat
                for i in range(size):
                    for u in range(M): V[i * M + u] = W[i] * q[(r + u) % M]
                size *= M; W[:size] = V[:size]
            acc[:] = 0
            for i in range(K):
                if W[i] > 1e-7:
                    for j in range(spr): acc[j] += W[i] * X[i, EDGE + j]
            z = np.exp(2j * np.pi * r / M)
            for j in range(spr): out[k * spr + j] += acc[j] * z
    return out


def moved(s, v): return np.r_[np.zeros(v), s[:len(s) - v]] if v >= 0 else np.r_[s[-v:], np.zeros(-v)]


def loud(e, fs, over=8.):
    """The part of e in narrow spots that stand far above their surroundings: other people's carriers and keying. Half-second pieces, 2 Hz steps."""
    n = int(fs / 2) // 2 * 2; hop = n // 2; win = np.sqrt(np.hanning(n + 1)[:n]); pad = np.r_[np.zeros(hop), e, np.zeros(n + hop)]; at = np.arange(0, len(pad) - n + 1, hop); F = np.fft.fft(pad[at[:, None] + np.arange(n)] * win, axis=1)
    f = np.fft.fftfreq(n, 1 / fs); band = np.flatnonzero(abs(f) < 400); band = band[np.argsort(f[band])]; p = abs(F[:, band]) ** 2; near = median_filter(p, (1, 61), mode="nearest") / np.log(2) + 1e-30
    keep = np.zeros_like(F); keep[:, band] = F[:, band] * np.maximum(0, 1 - over * near / np.maximum(p, 1e-30)); out = np.zeros(len(pad), complex)
    for i, v in zip(at, np.fft.ifft(keep, axis=1) * win): out[i:i + n] += v
    return out[hop:hop + len(e)]


class Cpm:
    """The receiver of explore/cpm.py for a stream made of parts. With one part it does exactly what the original does."""
    def __init__(self, size=128, longest=40., plan=(("8hs2", None),), run=5, every=(40,), opening=20, notch=True, honest=.5, thrifty=False, padding=False):
        """plan: (kind, seconds at which the part ends; None: the rest). A part ends on the known run nearest that time, and the next opens with a known run. every: spacing of known runs, per part (the last is repeated)."""
        self.honest, self.thrifty, self.padding, self.notch, self.bytes, self.run = honest, thrifty, padding, notch, size, run; self.parts, K, V, F = [], [], [], []; at = k0 = 0
        for i, (kind, until) in enumerate(plan):
            p = Part(kind, at, k0, 0); gap = every[min(i, len(every) - 1)]; n = int((longest - at / FS) * p.rate); rng = np.random.default_rng(5 + i); known = np.zeros(n, bool); k = opening if i == 0 else run; known[:k] = True; ends = [k]
            while k < n: k += gap - run + int(rng.integers(-gap // 4, gap // 4 + 1)); known[k:k + run] = True; k += run; ends.append(k)
            v = rng.integers(0, p.M, n)
            for s in np.r_[np.arange(0, ends[0], run), [e - run for e in ends[1:] if e <= n - 1]].astype(int): v[s:s + run] = ALIKE[p.M]
            flip = rng.integers(0, 2, (int((~known).sum()), p.b))
            if i == 0: whole = known.mean()                   # before the cut, so the tries fall at the same times as without a splice
            if until is not None: ends = np.array(ends); n = int(ends[abs(ends * p.sps + at - until * FS).argmin()]); known, v = known[:n], v[:n]; flip = flip[:(~known).sum()]
            p.n = n; self.parts.append(p); K.append(known); V.append(v); F.append(flip.ravel()); at += n * p.sps; k0 += n
        self.known, self.v, self.flip = np.concatenate(K), np.concatenate(V), np.concatenate(F); self.wide = max(p.M for p in self.parts); p = self.parts[0]; self.dec, self.R = p.dec, FS / p.dec; assert all(q.dec == p.dec and q.at % p.dec == 0 for q in self.parts)
        self.total = at; self.seconds = at / FS; self.code = Code(8 * size + 24, len(self.flip)); self.first = (8 * size + 24) / .93 / p.b / p.rate / (1 - whole); self.reach = int(REACH * self.R); self.fir = firwin(241, 285, fs=FS)
        # what each part's table must be turned by to line up with the first part's phase and tuning; and the samples at each join, which neither table holds but which are all known
        x = spliced(self.parts, V)[self.dec // 2:self.total:self.dec]; j = self.dec // 2 + self.dec * np.arange(len(x)); x = x * np.exp(1j * p.twist * j); E = np.eye(self.wide)[self.v]; self.turn = np.ones(len(x), complex); one = None
        for q in self.parts:
            m = slice(q.m0, q.m0 + q.n * q.spr); turn = np.exp(1j * (p.twist - q.twist) * j[m]); s = believed(E[q.k0:q.k0 + q.n, :q.M], table(q.kind), q.L, q.spr) * turn; c = np.vdot(s[q.L * q.spr:], x[m][q.L * q.spr:]); c /= abs(c); one = one or c; self.turn[m] = turn * c / one
        self.join = {q.m0: x[q.m0:q.m0 + q.L * q.spr] / one for q in self.parts[1:]}

    def heard_parts(self, n):
        """The parts in play among the first n symbols: part, its symbols in the stream, its samples."""
        for p in self.parts:
            if n > p.k0: e = min(n, p.k0 + p.n); yield p, slice(p.k0, e), slice(p.m0, p.m0 + (e - p.k0) * p.spr)

    def when(self, n):
        """Symbols -> audio samples."""
        p = [p for p in self.parts if n > p.k0][-1]; return p.at + (n - p.k0) * p.sps

    def count(self, t):
        """Seconds -> symbols, to the nearest."""
        p = [p for p in self.parts if t * FS > p.at][-1]; return min(p.k0 + p.n, p.k0 + max(1, round((t - p.at / FS) * p.rate)))

    def symbols(self, body):
        u = np.unpackbits(np.frombuffer(body + crc24(body).to_bytes(3, "big"), np.uint8)).astype(np.int64); c = self.code.send(u) ^ self.flip; v = self.v.copy(); at = 0
        for p in self.parts: d = p.k0 + np.flatnonzero(~self.known[p.k0:p.k0 + p.n]); v[d] = p.place[c[at:at + p.b * len(d)].reshape(-1, p.b) @ (1 << np.arange(p.b - 1, -1, -1))]; at += p.b * len(d)
        return v

    def send(self, body): v = self.symbols(body); return spliced(self.parts, [v[p.k0:p.k0 + p.n] for p in self.parts])[:self.total]

    def tries(self):
        t = self.first
        if self.parts[0].M == 16:                            # tries at the same times as the 8-phase stream, and further ones before, from where rate .93 is reached
            sent = np.cumsum(np.concatenate([np.where(self.known[p.k0:p.k0 + p.n], 0, p.b) for p in self.parts])); need = self.when(int(np.searchsorted(sent, self.code.k / .93)) + 1) / FS; t *= 4 / 3
            while t / 1.05 >= need: t /= 1.05
        while t < self.seconds: yield self.when(self.count(t)) / FS; t *= 1.05
        yield self.seconds

    def front(self, y):
        """Audio -> filtered, turned by the first part's twist throughout."""
        y = np.convolve(np.r_[np.zeros(120), y, np.zeros(120)], self.fir, "valid"); return y * np.exp(1j * self.parts[0].twist * (np.arange(len(y)) - 2000))

    def receive(self, y, since=0.):
        y = self.front(y)
        for t in self.tries():
            if t <= since: continue
            end = int((.25 + t + .014) * FS) - 120
            if end + 120 > len(y): return None
            r = self.attempt(y[:end], self.count(t))
            if r: return r, t

    def believed(self, P):
        """believed() part by part, in the first part's tuning; the join, where two glides overlap, is known."""
        out = []
        for p, k, m in self.heard_parts(len(P)):
            s = believed(P[k, :p.M], table(p.kind), p.L, p.spr) * self.turn[m]
            if p.m0: x = self.join[p.m0][:len(s)]; s[:len(x)] = x
            out.append(s)
        return np.concatenate(out)

    def certain(self, n):
        """Known symbols as probabilities, the others flat."""
        out = np.zeros((n, self.wide))
        for p, k, _ in self.heard_parts(n): out[k, :p.M] = np.where(self.known[k][:, None], np.eye(p.M)[self.v[k] % p.M], 1 / p.M)
        return out

    def tune(self, y, n):
        """Tuning error and timing (in audio samples) from the known runs: half-second pieces added in step, then by strength."""
        dec = self.dec; b = 2 * self.parts[0].spr; s = self.believed(self.certain(n)); q = b * (len(s) // b); s = s[:q]
        on = abs(s) ** 2 > .5; s = s * on; lags = np.arange(-48, 136, 4); idx = 2000 + dec // 2 + np.arange(q) * dec + lags[:, None]; C = np.where(idx < len(y), y[np.minimum(idx, len(y) - 1)], 0) * s.conj()
        C = C.reshape(len(lags), -1, b).sum(2); t = (np.arange(C.shape[1]) + .5) * b / self.R; F = np.arange(-6.5, 6.51, .25); keep = np.flatnonzero(abs(s).reshape(-1, b).sum(1)); C, t = C[:, keep], t[keep]
        E = C[:, None, :] * np.exp(-2j * np.pi * F[:, None] * t); c = np.concatenate([np.zeros((len(lags), len(F), 1)), np.cumsum(E, 2)], 2); a = np.arange(0, t[-1], .25); lo, hi = np.searchsorted(t, a), np.searchsorted(t, a + .5); J = np.sum(abs(c[:, :, hi] - c[:, :, lo]) ** 2, 2)
        U = np.array([np.convolve(J[:, i], np.ones(9), "same") for i in range(len(F))]).T; i, f = np.unravel_index(U.argmax(), U.shape); near = abs(np.arange(len(lags)) - i) <= 8
        p = np.maximum(J[:, f] - np.median(J), 0) * near; return F[f], int(round(np.sum(p * lags) / max(p.sum(), 1e-12))) if p.any() else lags[i]

    def cut(self, y, n, tuning):
        f, lag = tuning; last = list(self.heard_parts(n))[-1][0]; z = y[2000 + self.dec // 2 + lag::self.dec][:self.when(n) // self.dec + last.spr]; return z * np.exp(-2j * np.pi * f * np.arange(len(z)) / self.R)

    def listen(self, z, P, prior, now=None, heard=True):
        """As the original down to the weights w; then one search per part."""
        N = len(z); D = len(TAPS); far = np.ones(D, bool); far[NEAR] = False; total = np.mean(abs(z) ** 2)
        noise, strength, power = now or (np.full(N, total / 2), np.full(N, total / 2), np.full(D, total / D / 2))
        s = self.believed(P); s = np.r_[s, np.zeros(N + 8)][:N + 8]; S = np.array([moved(s, v)[:N] for v in TAPS]).T; var = np.maximum(0, 1 - abs(s[:N]) ** 2)
        H = fit_path(z, S, 1 / (noise + strength * var), power, self.R); power = np.mean(abs(H) ** 2, 0); power = np.maximum(power, 1e-3 * power.sum())
        strength = np.sum(abs(H) ** 2, 1); left = abs(z - np.sum(H * S, 1)) ** 2 + (strength * var if heard else -strength * var); sure = np.ones(N) if heard else (1 - var) ** 2 + .02
        floor = .02 * total; mean = max(floor, np.sum(left * sure) / np.sum(sure)); noise = np.maximum((smooth(left * sure, 16) * 33 + mean * 4) / (smooth(sure, 16) * 33 + 4), .3 * mean) + .003 * strength
        seen = np.array([smooth(abs(S[:, i]) ** 2 / (noise + strength * var), self.reach) * (2 * self.reach + 1) for i in range(D)]).T; doubt = np.sum(1 / (1 / power + seen), 1)      # how wrong the path may still be
        w = 1 / (noise + doubt + np.sum(abs(H[:, far]) ** 2, 1) * var); clean = z - np.sum(H[:, far] * S[:, far], 1); Q = np.zeros_like(P); parts = list(self.heard_parts(len(P)))
        for i, (p, k, m) in enumerate(parts):
            if i + 1 == len(parts): m = slice(m.start, N)     # as the original: the last search sees the samples past the last symbol too (and ignores them), and may be a sample short
            ww = w[m].copy(); a = (self.parts[0].twist - p.twist) * self.dec
            if i: before = parts[i - 1][0]; ww[:(before.L - 1) * before.spr + TAPS[-1]] = 0      # the glide of the last part still runs, or its echo: known symbols, nothing to learn
            if i + 1 < len(parts): ww[TAPS[0]:] = 0           # the early copies already carry the next part
            back = self.turn[m].conj(); Q[k, :p.M] = search(clean[m] * back, H[m][:, NEAR] * np.exp(-1j * a * TAPS[NEAR]), ww, table(p.kind), prior[k, :p.M].copy(), *maps(p.M, p.L), p.spr, TAPS[NEAR][0])
        self.heard = np.sum(H * S, 1); self.lastH = H; return Q, (noise, strength, power)

    def bits(self, Q, prior):
        """Soft bits of the unknown symbols, one flat row in the order sent. Q, prior: all symbols."""
        out = []
        for p, k, _ in self.heard_parts(len(Q)): u = ~self.known[k]; q = Q[k][u] * prior[k][u] + 1e-30; q = q[:, :p.M]; out.append(np.array([np.log(q[:, p.bit[:, j] == 0].sum(1) / q[:, p.bit[:, j] == 1].sum(1)) for j in range(p.b)]).T.ravel())
        return np.concatenate(out)

    def phases(self, l, out):
        """Soft bits, flat -> phase probabilities, written into the unknown rows of out."""
        at = 0
        for p, k, _ in self.heard_parts(len(out)):
            d = k.start + np.flatnonzero(~self.known[k]); q = 1 / (1 + np.exp(-l[at:at + p.b * len(d)].reshape(-1, p.b))); at += p.b * len(d); out[d, :p.M] = np.prod([np.where(p.bit[:, j] == 0, q[:, j, None], 1 - q[:, j, None]) for j in range(p.b)], 0)

    def begin(self, y, n):
        quiet = y - loud(y, FS) if self.notch else y; tuning = self.tune(quiet, n); raw = self.cut(y, n, tuning); z = self.cut(quiet, n, tuning)
        P = self.certain(n); prior = P.copy(); Q, state = self.listen(z, P, prior, None, False)
        for _ in range(2): g = Q ** .5 * prior; Q, state = self.listen(z, g / g.sum(1, keepdims=True), prior, state)      # refine the path from half-trusted guesses before the first decode
        return raw, P, prior, Q, state, self.heard

    def honesty(self, c):
        u, a, b = (np.tanh(v / 2) for v in self.code.halves(c)); s = [p * q for p, q in ((u, a), (u, b), (a, b))]; return np.sum(s) / (np.sum(np.square(s)) + 1e-9)

    def attempt(self, y, n, loops=10, begun=None):
        """As the original with the give-up rule and padding off; soft bits are flat."""
        code = self.code; raw, P, prior, Q, state, self.heard = begun or self.begin(y, n); P, prior = P.copy(), prior.copy(); k = code.k; d = sum(p.b * int((~self.known[s]).sum()) for p, s, _ in self.heard_parts(n)); slot = code.order[:d]; sign = 1 - 2 * self.flip[:d]; ext, before = np.zeros(k), np.zeros(d)
        count = lambda x: np.bincount(slot, x, 5 * k); scale = 1.
        for loop in range(loops):
            if loop: Q, state = self.listen(raw - loud(raw - self.heard, self.R) if self.notch else raw, P, prior, state)      # take out only what our own signal does not explain
            x = np.clip(self.bits(Q, prior) * sign - before, -40, 40)
            if self.honest:
                for _ in range(2): scale = float(np.clip(scale * max(self.honesty(count(x * scale)), .05) ** self.honest, .3, 1))
                x = x * scale
            if loop == 2 and known_bits(x) < .8 * k: return None              # far too little so far: wait for more signal
            full, ext = code.soft(count(x), ext, 3); b = np.packbits(full[:k] < 0).tobytes()
            if int.from_bytes(b[-3:], "big") == crc24(b[:-3]): return b[:-3]
            now = np.clip(full[slot], -30, 30); before = np.clip(now - x, -30, 30); self.phases(before * sign, prior); self.phases(now * sign, P)
        return None
