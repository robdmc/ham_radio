"""[limit/dense/cpmf.py: explore/cpm.py with a transmit filter the receiver knows; made by build.py, see CHANGES.md]
Constant-power modem with several gliding tones, read by phase: the general form of gmsk.py, with the same endless code.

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
FILTERS = {}                                                 # limit/dense: kind -> symmetric low-pass taps at 8 kHz applied to the sent samples and known to the receiver
TAPS = np.arange(-2, 3); NEAR = slice(0, 5)                  # echo copies fitted, in receiver samples either side of the middle; those inside the search (the rest are subtracted)


@lru_cache
def area(kind):
    """How much of a symbol's phase step is done, n samples after it starts."""
    M, sps, dec, f, L = KINDS[kind]; g = f((np.arange(L * sps) + .5) / sps - L / 2); return np.cumsum(g / g.sum())


def wave(kind, v):
    """Phases v (0..M-1) -> constant-power baseband at 8 kHz; symbol k's glide starts at sample k * sps."""
    M, sps, *_ = KINDS[kind]; a = 2 * ((v - np.r_[0, v[:-1]]) % M) - (M - 1); x = np.zeros((len(v) + 1) * sps); x[:len(v) * sps:sps] = a; g = np.diff(np.r_[0, area(kind)])
    w = np.exp(1j * np.pi / M * np.cumsum(np.convolve(x, g)[:len(x)])); return np.convolve(w, FILTERS[kind], "same") if kind in FILTERS else w      # limit/dense: the transmit filter


@lru_cache
def table(kind):
    """Receiver samples of the signal for every history of L + 1 phases, oldest first, oldest = 0 (others by rotation): histories x samples,
    from EDGE before the newest symbol's interval to EDGE after it. Symbols outside the history are taken at their mean. Untwisted."""
    M, sps, dec, _, L = KINDS[kind]; q = area(kind); done = lambda n: np.where(n < 0, 0, np.where(n >= len(q), 1, q[np.clip(n, 0, len(q) - 1)])); K = M ** L
    v = np.concatenate([np.zeros((1, K), int), np.array(np.unravel_index(np.arange(K), (M,) * L))]); a = 2 * (np.diff(v, axis=0) % M) - (M - 1); e = EDGE * dec; n = np.arange(-e, sps + e, dec) + dec // 2
    if kind in FILTERS:                                      # limit/dense: the same waveforms at every 8 kHz sample the filter reaches, filtered where tone 0 sits at 0 Hz, then thinned
        f = FILTERS[kind]; h = len(f) // 2; m = np.arange(-e - h, sps + e + h); full = np.exp(1j * np.pi / M * (sum(a[L - 1 - j][:, None] * done(m + j * sps) for j in range(L)) + (M - 1) * m / sps))
        twist = f * np.exp(1j * np.pi * (M - 1) / M * np.arange(-h, h + 1) / sps); return np.array([np.convolve(r, twist, "valid") for r in full])[:, n + e]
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


@nb.njit(cache=True, fastmath=True)
def rippled(P, X, L, spr):
    """limit/dense: average POWER of the signal given independent phase probabilities P, sample by sample (believed, with powers for samples and no turning)."""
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
                    for j in range(spr): acc[j] += W[i] * (X[i, EDGE + j].real ** 2 + X[i, EDGE + j].imag ** 2)
            z = 1.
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
    def __init__(self, size=128, longest=16., kind="8hs2", fixed=False, run=5, every=40, opening=20, notch=True, alike=(0, 3, 1, 1, 1), honest=.5, thrifty=True, padding=True):
        """size: useful bytes; longest: seconds until the sender gives up; fixed: one frame, one try; run, every: known symbols and their spacing;
        alike: these symbols in every known run, and over and over in the opening, so that a blind search (find.py) has one pattern to look for; chosen to resemble no steady tone. None: every run different, as first built.
        honest: how firmly soft bits that claim too much are scaled down (0: not at all); thrifty: give a try up early; padding: lean bits after the text's end toward the mask's (pad.py). 0, False, False: the receiver as first built."""
        self.honest, self.thrifty, self.padding = honest, thrifty, padding
        self.M, self.sps, self.dec, _, self.L = KINDS[kind]; M = self.M; self.kind, self.fixed, self.rate, self.R, self.spr = kind, fixed, FS / self.sps, FS / self.dec, self.sps // self.dec; self.b = b = M.bit_length() - 1
        n = int(longest * self.rate); self.notch, self.bytes, self.seconds = notch, size, n / self.rate; rng = np.random.default_rng(5); known = np.zeros(n, bool); known[:opening] = True; k = opening
        while k < n: k += every - run + int(rng.integers(-every // 4, every // 4 + 1)); known[k:k + run] = True; k += run
        self.known, self.v = known, rng.integers(0, M, n); self.data = np.flatnonzero(~known); self.code = Code(8 * size + 24, b * len(self.data)); self.first = (8 * size + 24) / .93 / b / self.rate / (1 - known.mean())
        self.starts = np.r_[np.arange(0, opening, run), [i for i in range(opening, n - run) if known[i] and not known[i - 1]]]
        if alike is not None and len(alike) == run:
            for i in self.starts: self.v[i:i + run] = alike
        self.run = run; gray = np.arange(M) ^ np.arange(M) >> 1; self.label = gray; self.place = np.argsort(gray); self.bit = (gray[:, None] >> np.arange(b - 1, -1, -1)) & 1; self.flip = rng.integers(0, 2, (len(self.data), b))      # flip: scrambling
        self.reach = int(REACH * self.R); self.fir = firwin(241, 285, fs=FS)

    def symbols(self, body):
        u = np.unpackbits(np.frombuffer(body + crc24(body).to_bytes(3, "big"), np.uint8)).astype(np.int64); c = self.code.send(u).reshape(-1, self.b) ^ self.flip; v = self.v.copy(); v[self.data] = self.place[c @ (1 << np.arange(self.b - 1, -1, -1))]; return v

    def send(self, body): return wave(self.kind, self.symbols(body))[:len(self.known) * self.sps]

    def tries(self):
        t = self.first
        while t < self.seconds and not self.fixed: yield round(t * self.rate) / self.rate; t *= 1.05
        yield self.seconds

    def front(self, y):
        """Audio as in modems.py -> filtered, tone 0 at 0 Hz: what attempt and begin take, cut to length. The same for every size."""
        y = np.convolve(np.r_[np.zeros(120), y, np.zeros(120)], self.fir, "valid"); return y * np.exp(1j * np.pi * (self.M - 1) / self.M * (np.arange(len(y)) - 2000) / self.sps)

    def receive(self, y, since=0.):
        """y as in modems.py. since: seconds of signal already tried in vain. Returns (body, seconds of signal needed) or None."""
        y = self.front(y)
        for t in self.tries():
            if t <= since: continue
            end = int((.25 + t + .014) * FS) - 120
            if end + 120 > len(y): return None
            r = self.attempt(y[:end], round(t * self.rate))
            if r: return r, t

    def tune(self, y, n):
        """Tuning error and timing (in audio samples) from the known runs: half-second pieces added in step, then by strength."""
        M, dec, spr = self.M, self.dec, self.spr; P = np.where(self.known[:n, None], np.eye(M)[self.v[:n]], 1 / M); s = believed(P, table(self.kind), self.L, spr); q = 2 * spr * (len(s) // (2 * spr)); s = s[:q]
        on = abs(s) ** 2 > .5; s = s * on; lags = np.arange(-48, 136, 4); idx = 2000 + dec // 2 + np.arange(q) * dec + lags[:, None]; C = np.where(idx < len(y), y[np.minimum(idx, len(y) - 1)], 0) * s.conj()
        C = C.reshape(len(lags), -1, 2 * spr).sum(2); t = (np.arange(C.shape[1]) + .5) * 2 * spr / self.R; w = max(2, int(.5 / (2 * spr / self.R))); F = np.arange(-6.5, 6.51, .25); keep = np.flatnonzero(abs(s).reshape(-1, 2 * spr).sum(1)); C, t = C[:, keep], t[keep]
        E = C[:, None, :] * np.exp(-2j * np.pi * F[:, None] * t); c = np.concatenate([np.zeros((len(lags), len(F), 1)), np.cumsum(E, 2)], 2); a = np.arange(0, t[-1], .25); lo, hi = np.searchsorted(t, a), np.searchsorted(t, a + .5); J = np.sum(abs(c[:, :, hi] - c[:, :, lo]) ** 2, 2)
        U = np.array([np.convolve(J[:, i], np.ones(9), "same") for i in range(len(F))]).T; i, f = np.unravel_index(U.argmax(), U.shape); near = abs(np.arange(len(lags)) - i) <= 8
        p = np.maximum(J[:, f] - np.median(J), 0) * near; return F[f], int(round(np.sum(p * lags) / max(p.sum(), 1e-12))) if p.any() else lags[i]      # the middle of what arrived, so echoes on either side fit

    def cut(self, y, n, tuning):
        f, lag = tuning; z = y[2000 + self.dec // 2 + lag::self.dec][:(n + 1) * self.spr]; return z * np.exp(-2j * np.pi * f * np.arange(len(z)) / self.R)

    def listen(self, z, P, prior, now=None, heard=True):
        """One look at the signal. P: what is believed of each phase, for fitting the path and removing echoes; prior: the part that did not come from
        listening; now: (noise, strength, power) from the last look;
        heard: P already draws on this signal. If not, what unknown symbols add is taken off the noise, and known stretches count most. Returns each phase's probabilities, prior left out, and the new state."""
        N, X = len(z), table(self.kind); D = len(TAPS); far = np.ones(D, bool); far[NEAR] = False; total = np.mean(abs(z) ** 2)
        noise, strength, power = now or (np.full(N, total / 2), np.full(N, total / 2), np.full(D, total / D / 2))
        s = believed(P, X, self.L, self.spr); s = np.r_[s, np.zeros(N + 8)][:N + 8]; S = np.array([moved(s, v)[:N] for v in TAPS]).T; var = np.maximum(0, (np.r_[rippled(P, X, self.L, self.spr).real, np.ones(N)][:N] if self.kind in FILTERS else 1) - abs(s[:N]) ** 2)
        H = fit_path(z, S, 1 / (noise + strength * var), power, self.R); power = np.mean(abs(H) ** 2, 0); power = np.maximum(power, 1e-3 * power.sum())
        strength = np.sum(abs(H) ** 2, 1); left = abs(z - np.sum(H * S, 1)) ** 2 + (strength * var if heard else -strength * var); sure = np.ones(N) if heard else (1 - var) ** 2 + .02
        floor = .02 * total; mean = max(floor, np.sum(left * sure) / np.sum(sure)); noise = np.maximum((smooth(left * sure, 16) * 33 + mean * 4) / (smooth(sure, 16) * 33 + 4), .3 * mean) + .003 * strength
        seen = np.array([smooth(abs(S[:, i]) ** 2 / (noise + strength * var), self.reach) * (2 * self.reach + 1) for i in range(D)]).T; doubt = np.sum(1 / (1 / power + seen), 1)      # how wrong the path may still be
        w = 1 / (noise + doubt + np.sum(abs(H[:, far]) ** 2, 1) * var)
        Q = search(z - np.sum(H[:, far] * S[:, far], 1), H[:, NEAR].copy(), w, X, prior, *maps(self.M, self.L), self.spr, TAPS[NEAR][0]); self.heard = np.sum(H * S, 1); return Q, (noise, strength, power)

    def bits(self, Q, prior):
        """Soft bits from phase probabilities (prior left in on purpose: the bits of one symbol help each other)."""
        q = Q * prior + 1e-30; return np.array([np.log(q[:, self.bit[:, j] == 0].sum(1) / q[:, self.bit[:, j] == 1].sum(1)) for j in range(self.b)]).T

    def phases(self, l):
        """Soft bits -> phase probabilities."""
        p = 1 / (1 + np.exp(-l)); return np.prod([np.where(self.bit[:, j] == 0, p[:, j, None], 1 - p[:, j, None]) for j in range(self.b)], 0)

    def begin(self, y, n):
        """First look at n symbols, using known ones only: the same for every message size, so that one look can serve to tell the size (talk.py)."""
        M = self.M; quiet = y - loud(y, FS) if self.notch else y; tuning = self.tune(quiet, n); raw = self.cut(y, n, tuning); z = self.cut(quiet, n, tuning); known = self.known[:n]
        P = np.where(known[:, None], np.eye(M)[self.v[:n]], 1 / M); prior = P.copy(); Q, state = self.listen(z, P, prior, None, False)
        for _ in range(2): g = Q ** .5 * prior; Q, state = self.listen(z, g / g.sum(1, keepdims=True), prior, state)      # refine the path from half-trusted guesses before the first decode
        return raw, P, prior, Q, state, self.heard

    def honesty(self, c):
        """How often the code's two halves and the plain bits agree, against how often they claim to. 1: the soft bits are as sure as they say; less: they claim too much."""
        u, a, b = (np.tanh(v / 2) for v in self.code.halves(c)); s = [p * q for p, q in ((u, a), (u, b), (a, b))]; return np.sum(s) / (np.sum(np.square(s)) + 1e-9)

    def attempt(self, y, n, loops=10, begun=None):
        code = self.code; raw, P, prior, Q, state, self.heard = begun or self.begin(y, n); P, prior = P.copy(), prior.copy(); known = self.known[:n]; d = int((~known).sum()); slot = code.order[:d * self.b].reshape(d, self.b); sign = 1 - 2 * self.flip[:d]; k = code.k; ext, before = np.zeros(k), np.zeros(slot.shape)
        count = lambda x: np.bincount(slot.ravel(), x.ravel(), 5 * k); scale, hx, hf = 1., [], []; guess = pad.Prior(self.bytes) if self.padding else None; need = lambda: guess.need() if guess else k
        if guess: before = np.r_[guess.l, np.zeros(4 * k)][slot]; some = np.flatnonzero(before.any(1)); at = np.flatnonzero(~known)[some]; prior[at] = P[at] = self.phases((before * sign)[some])      # the other bits of a symbol gain from a padding bit in it at once
        for loop in range(loops):
            if loop: Q, state = self.listen(raw - loud(raw - self.heard, self.R) if self.notch else raw, P, prior, state)      # take out only what our own signal does not explain
            x = np.clip(self.bits(Q[~known], prior[~known]) * sign - before, -40, 40)
            if self.honest:
                for _ in range(2): scale = float(np.clip(scale * max(self.honesty(count(x * scale)), .05) ** self.honest, .3, 1))
                x = x * scale
            if loop == 2 and known_bits(x) < .8 * need(): return None              # far too little so far: wait for more signal
            c = count(x)
            if guess:
                heard = c[:k] + ext
                for _ in range(3): guess.weigh(heard); full, ext = code.soft(np.r_[c[:k] + guess.l, c[k:]], ext, 1); heard = full[:k] - guess.l
            else: full, ext = code.soft(c, ext, 3)
            b = np.packbits(full[:k] < 0).tobytes()
            if int.from_bytes(b[-3:], "big") == crc24(b[:-3]): return b[:-3]
            hx.append(known_bits(x) / k); hf.append(known_bits(full[:k]) / k)
            if loop == 0: enough = hx[0] * k >= .75 * need() and scale >= .35
            # another listen is not worth it if the bits honestly held too little to begin with, nor once the decoder has stopped getting surer
            if self.thrifty and not (enough and (loop < 2 or hf[-1] >= .85 or hf[-1] - min(hf[-3:]) >= .05 and hf[-1] >= max(hf) or hx[-1] - hx[-3] >= .05)): return None
            now = np.clip(full[slot], -30, 30); before = np.clip(now - x, -30, 30); prior[~known] = self.phases(before * sign); P[~known] = self.phases(now * sign)
        return None
