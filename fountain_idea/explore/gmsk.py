"""Constant-power baseline of our own: Gaussian-smoothed MSK (BT 0.3) read by phase, with one endless code.

Signal: 400 symbols/s, one bit each, the frequency sliding between -100 and +100 Hz; power never changes. 500 Hz wide by the 26 dB rule.
The bits are differentially prepared, so what arrives is close to plain plus/minus-one signalling through a short known pulse.
Known bits: an opening run, then short runs scattered through the message, for tuning, timing and the first look at the path.
Code: message + 24-bit checksum -> turbo code (two 8-state encoders, rate 1/5), its bits sent in a shuffled order that keeps
going, repeating once all are used, until the receiver has enough. Any opening stretch is usable.
Receiver: retried as the signal gets longer. Each try finds tuning and timing from the known bits, then loops: fit the path
(delayed copies whose strengths drift smoothly), measure local noise, get soft bits allowing for overlap between symbols and
echoes, decode, and refit with what the decoder now believes.
"""
from functools import lru_cache
import numba as nb, numpy as np
from scipy.linalg import solveh_banded
from scipy.signal import firwin

FS, SPS, RATE = 8000, 20, 400                                # audio rate, samples per symbol, symbols/s
R = 800; DEC = FS // R                                       # receiver works at two samples per symbol
BT = .3; FIR = firwin(241, 285, fs=FS); HALF = 120
SPAN = 3                                                     # known pulse: +-SPAN symbols
TAPS = np.arange(-1, 5)                                      # echo copies the fit allows, in 1.25 ms steps from the main timing
MEM = 5                                                      # earlier symbols the soft-bit search keeps track of
POLY = 0x864CFB                                              # CRC-24

# ---------------------------------------------------------------- code


def crc24(b):
    c = 0xB704CE
    for x in b:
        c ^= x << 16
        for _ in range(8): c = (c << 1) ^ (POLY | 1 << 24 if c & 0x800000 else 0)
    return c


def _trellis():
    """8-state recursive encoder, feedback 13, outputs 15 and 17 (octal)."""
    nxt, out = np.zeros((8, 2), np.int64), np.zeros((8, 2, 2), np.int64)
    for s in range(8):
        r = [s >> 2 & 1, s >> 1 & 1, s & 1]                  # newest first
        for u in (0, 1):
            f = u ^ r[1] ^ r[2]; out[s, u] = f ^ r[0] ^ r[2], f ^ r[0] ^ r[1] ^ r[2]; nxt[s, u] = f << 2 | r[0] << 1 | r[1]
    return nxt, out


NXT, OUT = _trellis()


@nb.njit(cache=True)
def encode(u, nxt, out):
    s = 0; p = np.zeros((2, len(u)), np.int64)
    for i in range(len(u)): p[0, i] = out[s, u[i], 0]; p[1, i] = out[s, u[i], 1]; s = nxt[s, u[i]]
    return p


@nb.njit(cache=True, fastmath=True)
def lse(a, b): d = abs(a - b); return max(a, b) + (np.log1p(np.exp(-d)) if d < 8 else 0.)


@nb.njit(cache=True, fastmath=True)
def siso(lu, lp, nxt, out):
    """Soft values (log odds of bit 0) for message bits and both parities -> improved ones, everything included. Ends in any state."""
    n = len(lu); A = np.full((n + 1, 8), -1e9); A[0, 0] = 0; B = np.zeros(8); C = np.zeros(8); L = np.zeros((3, n))
    for i in range(n):
        for s in range(8):
            if A[i, s] < -1e8: continue
            for u in range(2):
                g = A[i, s] + (.5 - u) * lu[i] + (.5 - out[s, u, 0]) * lp[0, i] + (.5 - out[s, u, 1]) * lp[1, i]; t = nxt[s, u]; A[i + 1, t] = lse(A[i + 1, t], g)
        A[i + 1] -= A[i + 1].max()
    m = np.zeros((3, 2))
    for i in range(n - 1, -1, -1):
        m[:] = -1e9; C[:] = -1e9
        for s in range(8):
            for u in range(2):
                a, b = out[s, u, 0], out[s, u, 1]; g = B[nxt[s, u]] + (.5 - u) * lu[i] + (.5 - a) * lp[0, i] + (.5 - b) * lp[1, i]; C[s] = lse(C[s], g)
                g += A[i, s]; m[0, u] = lse(m[0, u], g); m[1, a] = lse(m[1, a], g); m[2, b] = lse(m[2, b], g)
        B[:] = C - C.max()
        for j in range(3): L[j, i] = m[j, 0] - m[j, 1]
    return L


@nb.njit(cache=True)
def apart(left, s):
    """Takes the first number at least s from each of the last s taken, over and over; stops short if there is none."""
    k = n = len(left); out = np.empty(k, np.int64)
    for i in range(k):
        for j in range(n):
            ok = True
            for w in out[max(0, i - s):i]:
                if abs(left[j] - w) < s: ok = False; break
            if ok: break
        else: return out[:i]
        out[i] = left[j]; left[j:n - 1] = left[j + 1:n].copy(); n -= 1
    return out


class Code:
    """k message bits -> an endless stream. order[i]: which of the 5k coded bits goes out i-th."""
    def __init__(self, k, n):
        rng = np.random.default_rng(k); self.k, s = k, int(np.sqrt(k / 2)); self.perm = self.spread(rng, k, s); q = rng.permutation(k)
        sys, p1, p2 = np.arange(k), np.arange(k, 3 * k).reshape(2, k), np.arange(3 * k, 5 * k).reshape(2, k); few = max(1, k // 24)
        first = np.r_[sys, p1[0, ::k // few], p2[0, ::k // few]]; rest = np.setdiff1d(np.r_[p1[0], p2[0]], first)
        o = np.r_[rng.permutation(first), rng.permutation(rest), rng.permutation(np.r_[p1[1], p2[1]])]
        while len(o) < n: o = np.r_[o, rng.permutation(5 * k)]
        self.order = o[:n]

    @staticmethod
    def spread(rng, k, s):
        """A shuffle in which neighbours land at least s apart."""
        while True:
            out = apart(rng.permutation(k), s)
            if len(out) == k: return out
            s = max(1, int(s * .95))

    def send(self, u): return np.r_[u, encode(u, NXT, OUT).ravel(), encode(u[self.perm], NXT, OUT).ravel()][self.order]

    def soft(self, L, state, rounds):
        """L: soft values of the 5k coded bits -> (believed values of all 5k, extrinsic memory)"""
        k = self.k; e2 = state; p1, p2 = L[k:3 * k].reshape(2, k), L[3 * k:].reshape(2, k)
        for _ in range(rounds):
            a = siso(L[:k] + e2, p1, NXT, OUT); e1 = a[0] - L[:k] - e2
            b = siso((L[:k] + e1)[self.perm], p2, NXT, OUT); t = np.empty(k); t[self.perm] = b[0]; e2 = t - L[:k] - e1
        return np.r_[t, a[1:].ravel(), b[1:].ravel()], e2

    def halves(self, L):
        """The plain message bits as heard, and what each half of the code, alone, makes of them: three separate opinions, as soft values."""
        k = self.k; u = L[:k]; b = np.empty(k); b[self.perm] = siso(u[self.perm], L[3 * k:].reshape(2, k), NXT, OUT)[0]; return u, siso(u, L[k:3 * k].reshape(2, k), NXT, OUT)[0] - u, b - u


# ---------------------------------------------------------------- signal


def wave(a):
    """+-1 symbols -> constant-power baseband at 8 kHz; symbol k is centred SPS * (k + 1) samples in."""
    d = np.repeat(a * np.r_[1, a[:-1]], SPS).astype(float); s = np.sqrt(np.log(2)) / (2 * np.pi * BT) * SPS; t = np.arange(-3 * SPS, 3 * SPS + 1)
    g = np.exp(-t ** 2 / (2 * s * s)); return np.exp(1j * np.pi / 2 * np.cumsum(np.convolve(d, g / g.sum(), "same")) / SPS)


def front(y, n0):
    """Filter and thin to 800 Hz; output m sits at input sample n0 + m * DEC. Turned back a quarter turn per symbol."""
    y = np.r_[np.zeros(HALF), y, np.zeros(HALF)]; m = (len(y) - 2 * HALF - n0) // DEC; z = np.convolve(y, FIR, "valid")[n0:][:m * DEC:DEC]; return z * np.exp(-1j * np.pi / 4 * np.arange(len(z)))


@lru_cache
def pulse():
    """What one symbol looks like after front(): complex, 2 samples per symbol, +-SPAN symbols. Fitted, since the signal is only nearly linear."""
    a = np.random.default_rng(0).integers(0, 2, 6000) * 2 - 1; z = front(wave(a), SPS); n = len(a); k = np.arange(20, n - 20); g = np.zeros(4 * SPAN + 1, complex); left = 0
    for ph in (0, 1):                                        # sample 2k + ph
        off = np.arange(-SPAN, SPAN + 1 - ph); A = a[k[:, None] - off].astype(float); w, *_ = np.linalg.lstsq(A, z[2 * k + ph], rcond=None); g[2 * SPAN + ph + 2 * off] = w; left += np.mean(abs(z[2 * k + ph] - A @ w) ** 2)
    return g, left / 2


def shape(s, g, n):
    """Symbols (or their variances) through the pulse, n samples at 800 Hz."""
    u = np.zeros(2 * len(s), g.dtype); u[::2] = s; v = np.convolve(u, g)[2 * SPAN:]; return np.r_[v, np.zeros(max(0, n - len(v)))][:n]


@nb.njit(cache=True, fastmath=True)
def soft_bits(y, h, w, prior, back, mem):
    """Soft values of each symbol, own prior left out. y: samples; h[m, l]: response at sample m to symbol m//2 + back - l, l = 0..mem;
    w: 1 / noise power. The best sums over all symbol patterns, forwards and backwards."""
    n = len(prior); S = 1 << mem; G = np.empty((n, 2 * S)); A = np.empty((n + 1, S)); A[0] = 0; B = np.zeros(S); C = np.zeros(S); out = np.zeros(n); p = np.zeros(2 * S, np.complex128)
    for k in range(n):                                       # k: newest symbol; bit 0 of the pattern
        G[k] = 0
        for ph in range(2):
            m = 2 * (k - back) + ph
            if m < 0 or m >= len(y): continue
            p[0] = 0
            for l in range(mem + 1): p[0] += h[m, l]
            for l in range(mem + 1):
                b = 1 << l
                for q in range(b): p[q + b] = p[q] - 2 * h[m, l]
            for q in range(2 * S): e = y[m] - p[q]; G[k, q] -= w[m] * (e.real ** 2 + e.imag ** 2)
        for q in range(2 * S): G[k, q] += (.5 - (q & 1)) * prior[k]
        for t in range(S): A[k + 1, t] = lse(A[k, t >> 1] + G[k, t], A[k, t >> 1 | S >> 1] + G[k, t | S])
        A[k + 1] -= A[k + 1].max()
    for k in range(n - 1, -1, -1):
        z0, z1 = -1e18, -1e18
        for s in range(S):
            g0, g1 = G[k, s << 1] + B[(s << 1) & (S - 1)], G[k, s << 1 | 1] + B[(s << 1 | 1) & (S - 1)]; C[s] = lse(g0, g1); z0 = lse(z0, A[k, s] + g0); z1 = lse(z1, A[k, s] + g1)
        B[:] = C - C.max(); out[k] = z0 - z1 - prior[k]
    return out


def known_bits(x):
    """How many bits' worth of information soft values x claim to carry."""
    p = 1 / (1 + np.exp(np.minimum(abs(x), 40))); return np.sum(1 + p * np.log2(p) + (1 - p) * np.log2(1 - p))


def smooth(x, half): c = np.cumsum(np.r_[0, x]); i = np.arange(len(x)); lo, hi = np.maximum(i - half, 0), np.minimum(i + half + 1, len(x)); return (c[hi] - c[lo]) / (hi - lo)


KNOT = .15                                                   # seconds between the points that describe a path's changing strength
ALIKE = lambda d: .75 * np.exp(-2 * (np.pi * .25 * d) ** 2) + .25 * np.exp(-2 * (np.pi * .8 * d) ** 2)      # how alike strengths d seconds apart are expected to be


@lru_cache(maxsize=256)
def drift(K, h):
    """What the fit expects of K points h seconds apart: each follows from the last two (which matches ALIKE at one and two steps). Inverse covariance, by diagonals."""
    r1, r2 = ALIKE(h), ALIKE(2 * h); a, b = np.linalg.solve([[1, r1], [r1, 1]], [r1, r2]); v = 1 - a * r1 - b * r2; Q = np.zeros((K, K)); Q[:2, :2] = np.linalg.inv([[1, r1], [r1, 1]])
    for k in range(2, K): c = np.array([-b, -a, 1.]); Q[k - 2:k + 1, k - 2:k + 1] += np.outer(c, c) / v
    return np.array([np.r_[np.diag(Q, j), np.zeros(j)] for j in range(3)])


@nb.njit(cache=True, fastmath=True)
def _gather(y, S, w, h, K):
    """Sums for the fit, in lower-banded form; unknowns ordered by time point, then copy."""
    n, D = S.shape; W = 4 * D; ab = np.zeros((W, K * D), np.complex128); v = np.zeros(K * D, np.complex128); B = np.zeros((n, 4)); at = np.zeros(n, np.int64); row = np.zeros(W, np.complex128)
    for m in range(n):
        x = m / h; q = min(int(x), K - 4); x -= q; at[m] = q; B[m, 0] = (1 - x) ** 3 / 6; B[m, 1] = 2 / 3 - x * x + x ** 3 / 2; x = 1 - x; B[m, 2] = 2 / 3 - x * x + x ** 3 / 2; x = 1 - x; B[m, 3] = x ** 3 / 6
        for i in range(4):
            for d in range(D): row[i * D + d] = B[m, i] * S[m, d]
        for i in range(W):
            c = row[i].conjugate() * w[m]; v[q * D + i] += c * y[m]
            for j in range(i + 1): ab[i - j, q * D + j] += c * row[j]
    return ab, v, B, at


def fit_path(y, S, w, power, R=R):
    """Strength of each delayed copy over time. S: samples x copies, what each would bring; w: weight per sample; power: expected per copy."""
    n, D = S.shape; K = max(1, int(np.ceil(n / R / KNOT))) + 3; h = n / (K - 3); ab, v, B, at = _gather(y, S, w, h, K); Q = drift(K, round(h / R, 6))
    for j in range(3): ab[j * D] += (Q[j][:, None] / power).ravel()
    x = solveh_banded(ab, v, lower=True, check_finite=False).reshape(K, D); return sum(B[:, i, None] * x[at + i] for i in range(4))


# ---------------------------------------------------------------- modem


class Gmsk:
    def __init__(self, size=128, longest=24., fixed=False, run=8, every=100, opening=32):
        """size: useful bytes; longest: seconds until the sender gives up; fixed: one frame of that length, one try, like an ordinary modem."""
        self.fixed = fixed
        self.bytes, self.seconds = size, longest; n = int(longest * RATE); rng = np.random.default_rng(5); known = np.zeros(n, bool); known[:opening] = True; k = opening
        while k < n: k += every - run + int(rng.integers(-every // 4, every // 4 + 1)); known[k:k + run] = True; k += run
        self.known = known; self.a = rng.integers(0, 2, n) * 2 - 1; self.data = np.flatnonzero(~known); self.code = Code(8 * size + 24, len(self.data)); self.first = (8 * size + 24) / .93 / RATE / (1 - known.mean())

    def symbols(self, body):
        u = np.unpackbits(np.frombuffer(body + crc24(body).to_bytes(3, "big"), np.uint8)).astype(np.int64); a = self.a.copy(); a[self.data] *= 1 - 2 * self.code.send(u); return a      # the known pattern also scrambles

    def send(self, body): return wave(self.symbols(body))

    def tries(self):
        t = self.first
        while t < self.seconds and not self.fixed: yield round(t * RATE) / RATE; t *= 1.05
        yield self.seconds

    def receive(self, y):
        z = front(y, 2000 + SPS)                             # sample 0: centre of symbol 0 if perfectly timed
        for t in self.tries():
            m = int((t + .014) * R) - HALF // DEC - 2
            if m > len(z): return None
            r = self.attempt(z[:m], round(t * RATE))
            if r: return r, t

    def tune(self, z, n):
        """Tuning error and timing from the known runs: pieces of about half a second added in step, then by strength."""
        g, _ = pulse(); s = shape(np.where(self.known[:n], self.a[:n], 0), g, len(z)); lags = np.arange(-6, 15); C = np.array([np.roll(z, -v) * s.conj() for v in lags]); C[:, -20:] = 0
        q = len(z) // 16; C = C[:, :q * 16].reshape(len(lags), q, 16).sum(2); w = 20; F = np.arange(-6.5, 6.51, .25); t = (np.arange(q) + .5) * 16 / R; J = 0
        E = C[:, None, :] * np.exp(-2j * np.pi * F[:, None] * t); c = np.concatenate([np.zeros((len(lags), len(F), 1)), np.cumsum(E, 2)], 2); ends = np.arange(0, q, w // 2); J = np.sum(abs(c[:, :, np.minimum(ends + w, q)] - c[:, :, ends]) ** 2, 2)
        T = np.array([np.convolve(J[:, i], np.ones(4), "same") for i in range(len(F))]).T; i, f = np.unravel_index(T.argmax(), T.shape); return F[f], lags[J[max(0, i - 2):i + 2, f].argmax() + max(0, i - 2)]

    def attempt(self, z, n, loops=10, info=None):
        g, extra = pulse(); f, lag = self.tune(z, n); M = len(z); y = z * np.exp(-2j * np.pi * f * np.arange(M) / R); y = y[max(0, lag):] if lag >= 0 else np.r_[np.zeros(-lag), y]; M = len(y)
        a, known = self.a[:n], self.known[:n]; slot = self.code.order[:(~known).sum()]; g2 = abs(g) ** 2; total = np.mean(abs(y) ** 2); D = len(TAPS)
        mean, var = np.where(known, a, 0.), np.where(known, 0., 1.); power = np.full(D, total / D / 2); noise = np.full(M, total / 2); prior = np.zeros(n); prior[known] = 60. * a[known]; ext = None
        P = np.zeros(M) + total / 2
        for loop in range(loops):
            s = shape(mean, g, M + 8); S = np.array([np.roll(s, v)[:M] for v in TAPS]).T; blur = shape(var, g2, M).real
            H = fit_path(y, S, 1 / (noise + P * blur), power); power = np.maximum(np.mean(abs(H) ** 2, 0), 1e-3 * np.mean(abs(H) ** 2, 0).sum()); P = np.sum(abs(H) ** 2, 1)
            # response of sample m to symbol m//2 + j
            J = np.arange(-6, 4); h = np.zeros((M, len(J)), complex)
            for i, v in enumerate(TAPS):
                for ph in (0, 1):
                    at = ph - 2 * J - v + 2 * SPAN; ok = (at >= 0) & (at < len(g)); h[ph::2, ok] += H[ph::2, i, None] * g[at[ok]]
            e = np.mean(abs(h) ** 2, 0); start = np.argmax(np.convolve(e, np.ones(MEM + 1), "valid")); inside = slice(start, start + MEM + 1); back = J[start + MEM]
            pad = np.r_[np.zeros(6), mean, np.zeros(12)]; pv = np.r_[np.zeros(6), var, np.zeros(12)]; at = np.minimum(np.arange(M) // 2, n + 2)[:, None] + J + 6; sym, sv = pad[at], pv[at]
            left = abs(y - np.sum(h * sym, 1)) ** 2 + np.sum(abs(h) ** 2 * sv, 1) if loop else np.maximum(smooth(abs(y) ** 2, 40) - P * .9, total * .05)
            base = np.mean(left); noise = (smooth(left, 12) * 25 + base * 8) / 33 + extra * P
            out = np.ones(len(J), bool); out[inside] = False; rest = np.sum((h * sym)[:, out], 1); w = 1 / (noise + np.sum((abs(h) ** 2 * sv)[:, out], 1))
            L = soft_bits(y - rest, h[:, inside][:, ::-1].copy(), w, prior, back, MEM); x = L[~known] * a[~known]
            if info is not None: info.append((f, lag, H, noise, x))
            if loop == 2 and known_bits(x) < .8 * self.code.k: return None      # far too little so far: wait for more signal
            c = np.bincount(slot, x, 5 * self.code.k); full, ext = self.code.soft(c, np.zeros(self.code.k) if ext is None else ext, 3)
            bits = (full[:self.code.k] < 0).astype(np.uint8); b = np.packbits(bits).tobytes()
            if int.from_bytes(b[-3:], "big") == crc24(b[:-3]): return b[:-3]
            now = np.clip(full[slot], -30, 30); prior[~known] = np.clip(full[slot] - x, -30, 30) * a[~known]; mean = np.where(known, a, 0.); mean[~known] = np.tanh(now / 2) * a[~known]; var = 1 - mean ** 2
        return None
