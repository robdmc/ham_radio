# /// script
# requires-python = ">=3.11"
# dependencies = ["numpy", "scipy", "numba"]
# ///
"""Blindly find and decode VARA HF signals anywhere in a wideband IQ recording. Receive only.

  uv run explore/vara.py RECORDING.wav [--out HITS.jsonl] [--seconds N]
  uv run explore/vara.py RECORDING.wav --inject 0,6 --each 3     add known faded frames at these SNRs and score them

Every frequency and start time is tested against patterns VARA always sends, using one shared spectrum per symbol
length, so the cost barely depends on how many channels there are. Three kinds of evidence:
  data      a data frame whose 16-bit checksum passes
  control   a tone sequence that VARA's generator can produce (all 2^24 states tried)
  sync      a data frame's fixed pattern fits far better than chance, but the checksum failed

The signal's layout and generator come from reading vara-by-ear (MIT, github.com/whatthebaud/vara-by-ear), which worked
them out from audio; the two seed numbers are as published in XARA's source (MIT). No VARA file is used.
"""
import argparse, binascii, json, struct, time
from collections import namedtuple
from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache
from pathlib import Path
import numba as nb, numpy as np, scipy.fft as sf
from scipy.signal import resample_poly

TABLE_SEED, WHITE_SEED = 43, 292
FS = 3000                      # each candidate is decoded as complex baseband at this rate; 0 Hz is VARA's 1500 Hz audio centre
MUL, ADD, MASK = 0xFD43FD, 0xC39EC3, 0xFFFFFF
RATES = {2: (1, 3, 1), 3: (1, 2, 2), 4: (2, 3, 4), 6: (4, 5, 8), 7: (5, 6, 10)}     # information, coded, parity spacing
GRAY = np.array([0, 1, 3, 2, 7, 6, 4, 5])
THREADS = 8

# ---------------------------------------------------------------- signal description


def draws(state, choices):
    """The generator: one whole number below each entry of `choices`. Returns (values, state)."""
    return _draws(state, np.asarray(choices, np.int64))


@nb.njit(cache=True)
def _draw(state, m):
    state = (state * MUL + ADD) & MASK
    return state, int(np.float32(np.float32(state) * np.float32(m)) / 16777216.0)


@nb.njit(cache=True)
def _draws(state, choices):
    out = np.empty(len(choices), np.int64)
    for i in range(len(choices)): state, out[i] = _draw(state, choices[i])
    return out, state


@nb.njit(cache=True)
def _permutation(state, n):
    out, seen, k = np.empty(n, np.int64), np.zeros(n, np.bool_), 0
    while k < n:
        state, v = _draw(state, n)
        if not seen[v]: seen[v] = True; out[k] = v; k += 1
    return out, state


def seeded(n):
    hi = struct.unpack("<Q", struct.pack("<d", float(n)))[0] >> 32
    return 0x86 | ((hi & 0xFFFF) ^ (hi >> 16)) << 8


Fsk = namedtuple("Fsk", "symbols sps first last step rate")                       # sps: samples per symbol at 3 kHz
Psk = namedtuple("Psk", "symbols carriers markers bps rate freqs span")
Ofdm = namedtuple("Ofdm", "symbols carriers markers bps rate qam n first")
_o = lambda c, m, f, n: [Ofdm(150, c, m, 2, 3, False, n, f), Ofdm(150, c, m, 2, 4, False, n, f), Ofdm(150, c, m, 2, 6, False, n, f),
                         Ofdm(150, c, m, 3, 4, False, n * 3 // 2, f), Ofdm(150, c, m, 3, 6, False, n * 3 // 2, f)]
_short = Ofdm(51, 11, 4, 5, 6, True, 2145, 27)
LAYOUT = {      # bandwidth: rows in the order their tables are drawn
    500: [Fsk(125, 128, 54, 74, 2, 2), Fsk(229, 64, 27, 37, 1, 2), Fsk(227, 64, 27, 37, 1, 3),
          Psk(394, 2, 18, 1, 3, (1350, 1650), .5), Psk(395, 2, 18, 2, 3, (1350, 1650), .5), Psk(376, 3, 12, 2, 3, (1320, 1500, 1680), 2),
          *_o(11, 4, 27, 3168), Ofdm(155, 11, 4, 4, 7, True, 5720, 27), Ofdm(155, 11, 4, 5, 6, True, 7150, 27),
          Psk(451, 2, 18, 2, 3, (1350, 1650), .5), Fsk(93, 128, 54, 74, 2, 2), _short, _short],
    2300: [Fsk(125, 128, 33, 96, 2, 2), Fsk(229, 64, 17, 48, 2, 2), Fsk(229, 64, 17, 48, 2, 3), Fsk(396, 32, 9, 24, 1, 3),
           Psk(376, 3, 12, 2, 3, (900, 1500, 2100), .5), Psk(365, 4, 9, 2, 3, (750, 1250, 1750, 2250), .5),
           Psk(355, 6, 6, 2, 3, tuple(range(700, 2301, 320)), 2), Psk(352, 8, 5, 2, 3, tuple(range(702, 2299, 228)), 2),
           Psk(349, 10, 4, 2, 3, tuple(range(555, 2446, 210)), 1),
           *_o(49, 1, 8, 14406), Ofdm(155, 49, 1, 4, 7, True, 26068, 8), Ofdm(155, 49, 1, 5, 6, True, 32585, 8), _short],
    2750: [Fsk(125, 128, 24, 103, 2, 2), Fsk(229, 64, 12, 51, 2, 2), Fsk(229, 64, 12, 51, 2, 3), Fsk(396, 32, 6, 25, 1, 3),
           Psk(376, 3, 12, 2, 3, (600, 1500, 2400), .5), Psk(365, 4, 9, 2, 3, (510, 1170, 1830, 2490), .5),
           Psk(355, 6, 6, 2, 3, tuple(range(450, 2551, 420)), 2), Psk(352, 8, 5, 2, 3, tuple(range(380, 2621, 320)), 2),
           Psk(349, 10, 4, 2, 3, tuple(range(375, 2626, 250)), 1), Psk(349, 13, 3, 2, 3, tuple(range(240, 2761, 210)), 1),
           *_o(59, 1, 3, 17346), Ofdm(155, 59, 1, 4, 7, True, 31388, 3), Ofdm(155, 59, 1, 5, 6, True, 39235, 3)]}


class Level:
    def __init__(self, bw, number, row, state):
        self.bw, self.number, self.row, self.kind = bw, number, row, type(row).__name__
        self.name = f"{bw}/{number}"
        num, den, self.period = RATES[row.rate]
        S = self.symbols = row.symbols - 1
        self.n = (S - 24) * 3 if self.kind == "Fsk" else row.carriers * (S - 1 - row.markers) * row.bps if self.kind == "Psk" else row.n
        self.k = (self.n - 12) // den * num
        self.channel, state = _permutation(state, self.n)
        self.turbo, state = _permutation(state, self.k)
        self.bytes = self.k // 8                          # with control byte and checksum
        if self.kind == "Fsk":
            bins = row.last - row.first + 1; choices = bins // row.step + (row.step > 1)
            hop, state = draws(state, [choices] * S)
            hop = row.first + row.step * hop + (np.arange(S) % 2 == 0) * (row.step > 1)
            acc, at, inc = np.float32(1), [], np.float32((row.symbols - 2) / 24)
            for _ in range(24): acc = np.float32(acc + inc); at.append(int(acc) - 2)
            self.pilot_at = np.array(at); self.pilot_value, state = draws(state, [8] * 24)
            self.bins = row.first + (hop[:, None] + row.step * np.arange(8) - row.first) % bins
            self.offsets = self.bins - row.sps // 2       # in tone spacings from the channel centre
            self.data = np.ones(S, bool); self.data[self.pilot_at] = False
            self.step_s = row.sps / FS
        else:
            qam = self.kind == "Ofdm" and row.qam; first = row.first if self.kind == "Ofdm" else 0
            self.marker = np.zeros((S, row.carriers), bool); shift = 2 if self.kind == "Ofdm" else 0
            for c in range(row.carriers):
                seen = set()
                while len(seen) < row.markers:
                    (v,), state = draws(state, [(row.symbols - 3) // 8 if qam else row.symbols - 8])
                    seen.add(3 + (first + c) % 2 + 8 * int(v) if qam else 5 + int(v))
                self.marker[[v - shift for v in seen], c] = True
            s = np.arange(S)[:, None] + 2; b = first + np.arange(row.carriers)
            self.pilot = ((s % 8 == 2) & (b % 2 == 0)) | ((s % 8 == 3) & (b % 2 == 1)) if qam else np.zeros_like(self.marker)
            self.marker &= ~self.pilot
            psk, ofdm = phase_tables()
            self.phase = (ofdm[first:first + row.carriers, :S] if self.kind == "Ofdm" else psk[:row.carriers, :S]).T
            if self.kind == "Psk":
                self.offsets = np.array(row.freqs) - 1500.; self.delay = np.array([0, 11, 21] if row.carriers == 3 else [16 * (c % 2) for c in range(row.carriers)])
                self.pulse = pulse(row.span, 1)
            else: self.offsets = (b - 32) * 46.875; self.delay = np.zeros(row.carriers, int)
            self.step_s = (32 if self.kind == "Psk" else 72) / FS
            usable = ~(self.marker | self.pilot)
            if not qam: usable[0] = False                 # the first symbol is only a phase reference
            self.cells = [np.flatnonzero(usable[:, c]) for c in range(row.carriers)]
        self.seconds = S * self.step_s
        self.after = state


@lru_cache
def phase_tables():
    def fill(rows, cuts):
        v, _ = draws(seeded(WHITE_SEED), [129] * (rows * cuts[1])); a = rows * cuts[0]
        return np.exp(2j * np.pi / 128 * np.hstack([v[:a].reshape(rows, -1), v[a:].reshape(rows, -1)]))
    return fill(13, (411, 471)), fill(128, (409, 469))


@lru_cache
def levels(bw):
    out, state = [], seeded(TABLE_SEED)
    for i, row in enumerate(LAYOUT[bw], 1): out.append(Level(bw, i, row, state)); state = out[-1].after
    return out


@lru_cache
def whitening():
    s = np.empty(40000, np.uint8); st = seeded(WHITE_SEED)
    for i in range(len(s)): st = (st * MUL + ADD) & MASK; s[i] = st >> 23
    return s


def pulse(span, over):
    """Symbol shape at 3 kHz times `over`: raised cosine one symbol wide, or root raised cosine."""
    n = np.arange(-int(32 * span) * over, int(32 * span) * over + 1); x = n / (32 * over)
    with np.errstate(divide="ignore", invalid="ignore"):
        if span == .5: x = x * 2; h = np.sinc(x) * np.cos(np.pi * x) / (1 - 4 * x * x); h[abs(abs(x) - .5) < 1e-9] = .5; return h
        h = 4 * np.cos(2 * np.pi * x) / (np.pi * (1 - 16 * x * x))
    h[abs(abs(x) - .25) < 1e-9] = ((1 + 2 / np.pi) + (1 - 2 / np.pi)) / 2
    return h


def qam_points(bps):
    if bps == 4:
        a = np.array([-3, -1, 3, 1]) * .2592725
        return np.array([a[v >> 2] + 1j * a[v & 3] for v in range(16)])
    q = .212132 * np.array([1 + 1j, 3 + 1j, 3 + 5j, 5 + 1j, 1 + 3j, 3 + 3j, 1 + 5j, 5 + 3j])
    return np.concatenate([q, q.conj(), -q.conj(), -q])


def points(level):
    b = level.row.bps
    if b > 3: return qam_points(b)
    return np.array({1: [1, -1], 2: [1, 1j, -1j, -1], 3: np.exp(.25j * np.pi * np.array([0, 1, 3, 2, -1, -2, 4, -3]))}[b], complex)

# ---------------------------------------------------------------- turbo code


@nb.njit(cache=True)
def _encode(info, turbo, period, n):
    k = len(info); out = np.zeros(n, np.uint8); r = np.zeros((2, 3), np.uint8); at = 0
    def step(q, u):
        fb = u ^ r[q, 0] ^ r[q, 1]; p = fb ^ r[q, 2] ^ r[q, 0]
        r[q, 0], r[q, 1], r[q, 2] = r[q, 1], r[q, 2], fb
        return p
    for t in range(k):
        p1, p2 = step(0, info[t]), step(1, info[turbo[t]])
        out[at] = info[t]; at += 1
        if t % period == 0: out[at] = p1; at += 1
        if t % period == period // 2: out[at] = p2; at += 1
    for _ in range(3):
        for q in range(2):
            u = r[q, 0] ^ r[q, 1]; out[at] = u; out[at + 1] = step(q, u); at += 2
    return out


@nb.njit(cache=True, fastmath=True, nogil=True)
def _siso(sys, par):
    """Best-path decoder for one 8-state code: the full value of every input bit."""
    n = len(sys); A = np.full((n + 1, 8), -1e18, np.float32); A[0, 0] = 0
    nxt, prt = np.empty((8, 2), np.int64), np.empty((8, 2), np.int64)
    for s in range(8):
        for u in range(2):
            fb = u ^ (s & 1) ^ (s >> 1 & 1); prt[s, u] = fb ^ (s >> 2) ^ (s & 1); nxt[s, u] = (s >> 1) | fb << 2
    for t in range(n):
        for s in range(8):
            for u in range(2):
                v = A[t, s] + u * sys[t] + prt[s, u] * par[t]; m = nxt[s, u]
                if v > A[t + 1, m]: A[t + 1, m] = v
        top = A[t + 1].max()
        for s in range(8): A[t + 1, s] -= top
    B, C, out = np.full(8, -1e18, np.float32), np.empty(8, np.float32), np.empty(n, np.float32); B[0] = 0
    for t in range(n - 1, -1, -1):
        b0 = b1 = np.float32(-1e30)
        for s in range(8):
            v0 = prt[s, 0] * par[t] + B[nxt[s, 0]]; v1 = sys[t] + prt[s, 1] * par[t] + B[nxt[s, 1]]
            C[s] = max(v0, v1); b0 = max(b0, A[t, s] + v0); b1 = max(b1, A[t, s] + v1)
        top = C.max()
        for s in range(8): B[s] = C[s] - top
        out[t] = b1 - b0
    return out


@nb.njit(cache=True, nogil=True)
def _turbo(soft, turbo, period, rounds):
    k = len(turbo); at = 0; s1, p1, s2, p2 = np.zeros(k + 3, np.float32), np.zeros(k + 3, np.float32), np.zeros(k + 3, np.float32), np.zeros(k + 3, np.float32)
    for t in range(k):
        s1[t] = soft[at]; at += 1
        if t % period == 0: p1[t] = soft[at]; at += 1
        if t % period == period // 2: p2[t] = soft[at]; at += 1
    for j in range(k, k + 3): s1[j], p1[j], s2[j], p2[j] = soft[at], soft[at + 1], soft[at + 2], soft[at + 3]; at += 4
    ext, full, a, b = np.zeros(k, np.float32), np.zeros(k, np.float32), s1.copy(), s2.copy()
    for _ in range(rounds):
        a[:k] = s1[:k] + ext; f = _siso(a, p1)[:k]; f = np.float32(.75) * (f - a[:k])
        for i in range(k): b[i] = s1[turbo[i]] + f[turbo[i]]
        g = _siso(b, p2)[:k]
        for i in range(k): full[turbo[i]] = g[i]; ext[turbo[i]] = np.float32(.75) * (g[i] - b[i])
    return full > 0


def crc(b): return (binascii.crc_hqx(b, 0xFFFF) ^ 0xFFFF).to_bytes(2, "big")


def unpack(level, received):
    """Soft values in on-air order -> the frame without its checksum, or None."""
    soft = np.zeros(level.n, np.float32); m = min(level.n, len(received)); soft[level.channel[:m]] = received[:m]
    bits = _turbo(soft / (np.mean(abs(soft)) + 1e-20), level.turbo, level.period, 8)[:level.bytes * 8]
    b = np.packbits(bits ^ whitening()[:len(bits)]).tobytes()
    return b[:-2] if crc(b[:-2]) == b[-2:] else None

# ---------------------------------------------------------------- transmit side, for tests only


def modulate(level, body, over=4):
    """One frame as complex baseband at 12 kHz, unit average power. body: level.bytes - 2 bytes."""
    b = np.unpackbits(np.frombuffer(body + crc(body), np.uint8)); info = np.pad(b, (0, level.k - len(b))) ^ whitening()[:level.k]      # filler bits are whitened too: seen on the air at 500/3
    air = _encode(info, level.turbo, level.period, level.n)[level.channel]; fs = FS * over
    if level.kind == "Fsk":
        value = np.empty(level.symbols, int); value[level.pilot_at] = level.pilot_value
        value[level.data] = GRAY[air.reshape(-1, 3) @ [4, 2, 1]]
        f = level.offsets[np.arange(level.symbols), value] * FS / level.row.sps
        return np.exp(2j * np.pi * np.cumsum(np.repeat(f, level.row.sps * over)) / fs)
    bps = level.row.bps; count = sum(map(len, level.cells)); air = np.pad(air, (0, max(0, count * bps - len(air))))
    sent = points(level)[air[:count * bps].reshape(-1, bps) @ (1 << np.arange(bps)[::-1])]
    cells = np.ones((level.symbols, level.row.carriers), complex); at = 0
    for c, rows in enumerate(level.cells): cells[rows, c] = sent[at:at + len(rows)]; at += len(rows)
    if bps > 3:
        for r in range(1, level.symbols): cells[r, level.marker[r]] = cells[r - 1, level.marker[r]]
    else: cells = np.cumprod(cells, 0)
    cells *= level.phase.conj()
    if level.kind == "Ofdm":
        X = np.zeros((level.symbols, 64 * over), complex); X[:, (level.offsets / 46.875).astype(int)] = cells
        x = np.fft.ifft(X, axis=1); y = np.hstack([x[:, -8 * over:], x]).ravel()
    else:
        h = pulse(level.row.span, over); y = np.zeros((level.symbols * 32 + 200) * over, complex); t = np.arange(len(y)) / fs
        for c in range(level.row.carriers):
            z = np.zeros(len(y), complex); z[(100 + level.delay[c] + 32 * np.arange(level.symbols)) * over] = cells[:, c]
            y += np.convolve(z, h, "same") * np.exp(2j * np.pi * level.offsets[c] * (t - 100 / FS))
        y = y[(100 - 16) * over:(100 - 16 + 32 * level.symbols + 32) * over]
    return y / np.sqrt(np.mean(abs(y) ** 2))

# ---------------------------------------------------------------- decoding one candidate


def cut(x, fs, f, t, seconds):
    """`seconds` from time t, centred on f, at 3 kHz."""
    R = fs // FS; n = int(seconds * FS); i = int(round(t * fs)); a = np.zeros(n * R, np.complex64)
    lo, hi = max(i, 0), min(i + n * R, len(x))
    if hi > lo: a[lo - i:hi - i] = x[lo:hi]
    X = sf.fft(a); k = np.arange(-(n // 2), n - n // 2); Y = np.empty(n, np.complex64); Y[k % n] = X[(k + round(f * seconds_of(n))) % len(a)]
    return sf.ifft(Y), round(f * seconds_of(n)) / seconds_of(n)


def seconds_of(n): return n / FS


def shift(z, f): return z * np.exp(-2j * np.pi * f / FS * np.arange(len(z)))


PAD = .15      # seconds kept before the expected start


def tone_grid(level, z, f, start):
    s = level.row.sps; w = shift(z, f)[start:start + s * level.symbols].reshape(-1, s); X = abs(np.fft.fft(w, axis=1)) ** 2
    return X, np.take_along_axis(X, level.offsets % s, 1)


def decode_fsk(level, z):
    s, S = level.row.sps, level.symbols; base = int(PAD * FS); spacing = FS / s; best = (-1, 0, 0)
    for dt in range(-s // 4, s // 4 + 1, s // 16):
        if base + dt < 0 or base + dt + s * S > len(z): continue
        for df in np.arange(-3, 4) / 8 * spacing:
            _, e = tone_grid(level, z, df, base + dt); e = e[level.pilot_at]
            q = (e[np.arange(24), level.pilot_value] / (e.sum(1) + 1e-20)).mean()
            if q > best[0]: best = (q, df, dt)
    if best[0] < 0: return None
    q, df, dt = best; X, e = tone_grid(level, z, df, base + dt)
    floor = np.take_along_axis(np.broadcast_to(np.median(X, 0), X.shape), level.offsets % s, 1)      # a steady carrier sits in one bin throughout
    a = np.sqrt(np.clip(e - floor, 0, None))[level.data][:, GRAY]                                    # columns are now bit patterns
    soft = np.stack([a[:, [4, 5, 6, 7]].max(1) - a[:, [0, 1, 2, 3]].max(1), a[:, [2, 3, 6, 7]].max(1) - a[:, [0, 1, 4, 5]].max(1),
                     a[:, [1, 3, 5, 7]].max(1) - a[:, [0, 2, 4, 6]].max(1)], 1)
    return unpack(level, soft.ravel()), q, df, dt / FS


def cells_of(level, z, f, start):
    """(symbols, carriers) with the phase table removed."""
    w = shift(z, f); S = level.symbols
    if level.kind == "Ofdm":
        if start < 0 or start + 72 * S > len(w): return None
        return np.fft.fft(w[start + 72 * np.arange(S)[:, None] + np.arange(64)], axis=1)[:, (level.offsets / 46.875).astype(int)] * level.phase
    n = np.arange(len(w)) - start; out = np.empty((S, level.row.carriers), complex)
    for c in range(level.row.carriers):
        at = start + level.delay[c] + 32 * np.arange(S)
        if at[0] < 0 or at[-1] >= len(w): return None
        out[:, c] = np.convolve(w * np.exp(-2j * np.pi * level.offsets[c] / FS * n), level.pulse, "same")[at]
    return out * level.phase


def fit(level, y):
    """(how well the repeated cells repeat, 0 to 1; tuning error in Hz)"""
    z = (y[1:] * y[:-1].conj())[level.marker[1:]]; m = np.mean(z / (abs(z) + 1e-20))
    return abs(m), np.angle(m) / (2 * np.pi * level.step_s)


def soft_bits(points, bps, metric):
    lab = np.arange(len(points)); out = np.empty((len(metric), bps))
    for b in range(bps):
        one = (lab >> (bps - 1 - b) & 1) == 1; out[:, b] = metric[:, one].max(1) - metric[:, ~one].max(1)
    return out.ravel()


def decode_phase(level, z):
    base = int(PAD * FS); q0, df, dt0 = -1, 0, 0; pts, bps, S = points(level), level.row.bps, level.symbols
    for dt in (range(-8, 9, 2) if level.kind == "Psk" else range(-6, 7, 3)):
        y = cells_of(level, z, 0, base + dt)
        if y is None: continue
        q, e = fit(level, y)
        if q > q0: q0, df, dt0 = q, e, dt
    if q0 < 0: return None
    tries = []
    for dt in range(dt0 - 3, dt0 + 4):
        y = cells_of(level, z, df, base + dt)
        if y is not None: q, e = fit(level, y); tries.append((q, dt, e, y))
    tries.sort(key=lambda v: -v[0]); body = None
    for q, dt, e, y in tries[:2]:
        y = y * np.exp(-2j * np.pi * e * level.step_s * np.arange(S))[:, None]; soft = []
        if bps > 3:                                       # absolute cells, read against known ones
            err = []
            for c, rows in enumerate(level.cells):
                p = np.flatnonzero(level.pilot[:, c]); h = np.interp(np.arange(S), p, y[p, c].real) + 1j * np.interp(np.arange(S), p, y[p, c].imag)
                d = abs(y[rows, c][:, None] - h[rows][:, None] * pts) ** 2; err.append(d.min(1).mean()); soft.append(-d)
            soft = [soft_bits(pts, bps, d) for d in soft]; soft = np.concatenate(soft) / (np.mean(err) + 1e-20)
        else:                                             # each cell against the one before it
            d = y[1:] * y[:-1].conj()
            soft = np.concatenate([soft_bits(pts, bps, (v[:, None] * pts.conj()).real / (np.mean(abs(v)) + 1e-20))
                                   for v in (d[rows - 1, c] for c, rows in enumerate(level.cells))])
        body = unpack(level, soft)
        if body: break
    return body, tries[0][0], df, tries[0][1] / FS


def decode(x, fs, level, f, t):
    z, f0 = cut(x, fs, f, t - PAD, level.seconds + 2 * PAD)
    r = (decode_fsk if level.kind == "Fsk" else decode_phase)(level, z)
    return None if r is None else (r[0], r[1], f0 + r[2], t + r[3])

# ---------------------------------------------------------------- wideband search


@nb.njit(parallel=True, fastmath=True, cache=True)
def scan_tones(P, rows, cols, want, pad, nt, nf, S):
    """Pilot tones: the wanted tone's share of the eight possible ones, summed over 24 pilots, for every start and frequency."""
    for t in nb.prange(nt):
        acc = np.zeros(nf, np.float32)
        for p in range(len(rows)):
            r = P[t + rows[p]]; a, b, c, d, e, g, h, i = [cols[p, j] + pad for j in range(8)]; w = want[p] + pad
            for f in range(nf):
                acc[f] += r[f + w] / (r[f + a] + r[f + b] + r[f + c] + r[f + d] + r[f + e] + r[f + g] + r[f + h] + r[f + i] + np.float32(1e-20))
        S[t] = acc


@nb.njit(parallel=True, cache=True)
def peaks(S, thr, dt, df):
    """(row, column) of every point over thr that nothing within dt rows and df columns beats."""
    mark = np.zeros(S.shape, np.bool_); T, F = S.shape
    for t in nb.prange(T):
        for f in range(F):
            v = S[t, f]
            if v <= thr: continue
            ok = True
            for i in range(max(0, t - dt), min(T, t + dt + 1)):
                for j in range(max(0, f - df), min(F, f + df + 1)):
                    if S[i, j] > v or (S[i, j] == v and (i, j) < (t, f)): ok = False; break
                if not ok: break
            mark[t, f] = ok
    return np.nonzero(mark)


@nb.njit(parallel=True, fastmath=True, cache=True)
def scan_repeats(Re, Im, rows, cols, cr, ci, pad, nt, nf, S):
    """Repeated cells: unit vectors that all point the same way when a frame starts here."""
    for t in nb.prange(nt):
        a, b = np.zeros(nf, np.float32), np.zeros(nf, np.float32)
        for m in range(len(rows)):
            r, i, k, x, y = Re[t + rows[m]], Im[t + rows[m]], cols[m] + pad, cr[m], ci[m]
            for f in range(nf): a[f] += r[f + k] * x - i[f + k] * y; b[f] += r[f + k] * y + i[f + k] * x
        for f in range(nf): a[f] = a[f] * a[f] + b[f] * b[f]
        S[t] = a


@nb.njit(parallel=True, fastmath=True, cache=True)
def comb_share(P, first, count, pad, nf, out, which):
    """The strongest of `count` tones two spacings apart, as a share of their total, and which one it is."""
    for t in nb.prange(P.shape[0]):
        r = P[t]; top, tot, arg = np.zeros(nf, np.float32), np.zeros(nf, np.float32), np.zeros(nf, np.int32)
        for c in range(count):
            k = first + 4 * c + pad
            for f in range(nf):
                v = r[f + k]; tot[f] += v
                arg[f] = c if v > top[f] else arg[f]; top[f] = v if v > top[f] else top[f]
        for f in range(nf): out[t, f] = top[f] / (tot[f] + np.float32(1e-20)); which[t, f] = arg[f]


@nb.njit(parallel=True, fastmath=True, cache=True)
def scan_control(R, which, n, alternate, nt, nf, S):
    """Mean share over n symbols. A symbol counts only if its tone moved: steady signals and their skirts score nothing."""
    for t in nb.prange(nt):
        a = np.zeros(nf - 2, np.float32)
        for i in range(n):
            j = max(i, 1); r, w, v = R[t + 4 * i], which[t + 4 * j], which[t + 4 * (j - 1)]
            k = 2 if alternate and i % 2 == 0 else 0; q = 2 if alternate and j % 2 == 0 else 0; u = 2 - q if alternate else 0
            for f in range(nf - 2): a[f] += r[f + k] if w[f + q] != v[f + u] else np.float32(0)
        S[t, :nf - 2] = a


@nb.njit(cache=True)
def _index(count, span):
    """Every generator state, grouped by the first `span` tones it produces: (states, where each group starts)."""
    base = count * 7; keys = np.empty(1 << 24, np.int32); starts = np.zeros(base ** span + 1, np.int64)
    for s0 in range(1 << 24):
        s, k = s0, 0
        for _ in range(span): s, b = _draw(s, count); s, j = _draw(s, 7); k = k * base + 7 * b + j
        keys[s0] = k; starts[k + 1] += 1
    starts = np.cumsum(starts); at, out = starts.copy(), np.empty(1 << 24, np.int32)
    for s0 in range(1 << 24): out[at[keys[s0]]] = s0; at[keys[s0]] += 1
    return out, starts


@lru_cache
def state_index(count): return _index(count, 3 if count == 2 else 2)


@nb.njit(cache=True, nogil=True)
def _find(picks, order, span, count, misses, states, starts):
    top, best, n = 0, 0, len(picks); inv = pow_inverse()
    for i in order:
        k = 0
        for m in range(span): k = k * count * 7 + picks[i + m]
        for q in range(starts[k], starts[k + 1]):
            s = np.int64(states[q])
            for _ in range(2 * i): s = ((s - ADD) * inv) & MASK
            s0, bad = s, 0
            for m in range(n):
                s, u = _draw(s, count); s, v = _draw(s, 7)
                if 7 * u + v != picks[m]:
                    bad += 1
                    if bad > misses: break
            if bad <= misses and n - bad > top: top, best = n - bad, s0
        if top: break
    return best, top


def find_state(tones, clear, count, first, alternate, misses):
    """The generator state that explains the most tones: (state, tones explained). Trusts the clearest neighbouring
    tones, three places in turn, and looks up the few thousand states that produce them. clear: how clear each tone is."""
    span = 3 if count == 2 else 2; picks = (tones - first - (np.arange(len(tones)) % 2 == 0) * bool(alternate)) // 2
    order = np.argsort(-np.min([clear[k:len(clear) - span + 1 + k] for k in range(span)], 0))[:3]
    return _find(picks, order, span, count, misses, *state_index(count))


@nb.njit(cache=True, nogil=True)
def pow_inverse():
    r = 1
    for _ in range(5): r = (r * (2 - MUL * r)) & MASK
    return r


FAMILY = {1: (2, 50), 2: (5, 29), 3: (6, 22)}                    # control tones: groups, first tone. 1 is 500 Hz, 2 is 2300, 3 is 2750
CONTROL = {31: (.50, .42, 18), 15: (.62, .55, 12)}               # symbols: (shape score needed at 500 Hz, at 2300 and 2750, tones that must be explained)
TONE_FLOOR = 8.6                                                  # of 24; noise averages 3
CHANCE = 1e-7                                                     # repeated cells: chance per start and frequency in noise
SURE = 1e-13                                                      # reported as VARA even if the checksum fails


def spectrum(x, start, count, hop, win, size):
    v = np.lib.stride_tricks.sliding_window_view(x[start:start + count * hop + len(win)], len(win))[::hop][:count]
    return sf.fftshift(sf.fft(v * win, size, axis=1, workers=THREADS), 1)


def merge(hits, dt, df):
    """Best first, one per place. hits: (score, level, f, t, ...)"""
    keep, grid = [], {}
    for h in sorted(hits, key=lambda h: -h[0]):
        a, b = int(h[2] // df), int(h[3] // dt)
        if any(abs(h[2] - k[2]) < df and abs(h[3] - k[3]) < dt for i in (-1, 0, 1) for j in (-1, 0, 1) for k in grid.get((a + i, b + j), [])): continue
        keep.append(h); grid.setdefault((a, b), []).append(h)
    return keep


CLOCK = {}


def lap(name, since): CLOCK[name] = CLOCK.get(name, 0) + time.time() - since; return time.time()


def search(x, fs, lv, control=True):
    """Candidate data frames [(score 0-1, level, Hz, s, chance)] and control frames [(symbols matched, of, bandwidth family, Hz, s, state)]."""
    R = fs // FS; overlap = max(l.seconds for l in lv) + .2; block = 20 if fs <= 48000 else 6
    data, shapes = {l.name: [] for l in lv}, []
    x = np.concatenate([x, np.zeros(int((overlap + .5) * fs), np.complex64)])
    total = len(x) / fs - overlap - .4
    for b0 in np.arange(0, total, block):
        start = int(b0 * fs); seconds = min(block, total - b0)
        clock = time.time()
        for sps in (128, 64, 32):
            use = [l for l in lv if l.kind == "Fsk" and l.row.sps == sps]
            if not use: continue
            hop, size = sps * R // 4, 2 * sps * R; nt = int(seconds * fs / hop); n = nt + int(overlap * fs / hop)
            pad = 2 * 54; P = abs(spectrum(x, start, n, hop, np.ones(sps * R, np.float32), size)) ** 2; nf = size; P = np.pad(P, ((0, 0), (pad, pad)), mode="wrap")
            for l in use:
                S = np.zeros((nt, nf), np.float32); o = l.offsets[l.pilot_at] * 2
                scan_tones(P, l.pilot_at * 4, o, o[np.arange(24), l.pilot_value], pad, nt, nf, S)
                data[l.name] += [(S[r, q] / 24, l, (q - size // 2) * fs / size, b0 + r * hop / fs, None) for r, q in zip(*peaks(S, TONE_FLOOR, 4, 2))]
            if sps == 128 and control:
                for fam, (groups, first) in FAMILY.items():
                    share, which = np.empty((n, nf), np.float32), np.empty((n, nf), np.uint8); comb_share(P, 2 * (first - 64), groups * 7, pad, nf, share, which)
                    for count, need in CONTROL.items():
                        thr = need[0 if fam == 1 else 1]
                        S = np.zeros((nt, nf), np.float32); scan_control(share, which, count, fam != 1, nt, nf, S)
                        shapes += [(S[r, c] / count, (fam, count), (c - size // 2) * fs / size, b0 + r * hop / fs) for r, c in zip(*peaks(S, thr * count, 30, 4))]
        clock = lap("tones", clock)
        for kind in ("Psk", "Ofdm"):
            use = [l for l in lv if l.kind == kind]
            if not use: continue
            size = 2048 * fs // 48000; step = fs / size; hop = 8 * R; nt = int(seconds * fs / hop); lag = 4 if kind == "Psk" else 9
            n = nt + int(overlap * fs / hop) + lag; win = np.repeat(1, 64 * R).astype(np.float32) if kind == "Ofdm" else np.interp(np.arange(32 * R) / R, np.arange(33), pulse(.5, 1)).astype(np.float32)
            Y = spectrum(x, start, n, hop, win, size); D = Y[lag:] * Y[:-lag].conj(); D /= abs(D) + 1e-20; pad = 64
            Re, Im = (np.pad(v, ((0, 0), (pad, pad)), mode="wrap") for v in (D.real, D.imag)); del Y, D
            for l in use:
                r, c = np.nonzero(l.marker); w = l.phase[r, c] * l.phase[r - 1, c].conj()
                if kind == "Psk": w = w * np.exp(-2j * np.pi * l.offsets[c] * l.step_s)
                rows = lag * (r - 1) + np.round(l.delay[c] / 8).astype(int); M = len(r); thr = -np.log(CHANCE) * M
                S = np.zeros((nt, size), np.float32)
                scan_repeats(Re, Im, rows, np.round(l.offsets[c] / step).astype(int), w.real.astype(np.float32), w.imag.astype(np.float32), pad, nt, size, S)
                lead = 16 / FS if kind == "Psk" else 0       # the window starts half a symbol before the pulse's peak
                data[l.name] += [(np.sqrt(S[i, k]) / M, l, (k - size // 2) * step, b0 + i * hop / fs + lead, float(np.exp(-S[i, k] / M))) for i, k in zip(*peaks(S, thr, 4, 2))]
        lap("repeats", clock)
    clock = time.time(); hits = [h for v in data.values() for h in merge(v, .25, 60)]
    def check(h):
        _, (fam, count), f, t = h; groups, first = FAMILY[fam]; need = CONTROL[count][2]     # any stretch of a frame will do, so t may be a few symbols off
        z, f0 = cut(x, fs, f, t, count * 128 / FS); X = abs(np.fft.fft(z.reshape(-1, 128), axis=1)) ** 2
        rows = np.arange(count); par = (rows % 2 == 0) * (fam != 1); E = X[rows[:, None], (first + 2 * np.arange(groups * 7) + par[:, None] - 64) % 128]
        tones = first + par + 2 * E.argmax(1); clear = E.max(1) / (E.sum(1) + 1e-20)
        state, got = find_state(tones, clear, groups, first, fam != 1, count - need)
        return (int(got), count, fam, f0, t, int(state)) if got >= need else None
    if shapes: [state_index(g) for g, _ in FAMILY.values()]       # build once, before the threads need it
    with ThreadPoolExecutor(THREADS) as pool: found = [c for c in pool.map(check, shapes) if c]
    lap("control check", clock)
    # a session reuses its tone set, so keep one report per place: the best-explained one
    controls = [(g, n, fam, f, t, s) for _, g, f, t, n, fam, s in merge([(g / n, g, f, t, n, fam, s) for g, n, fam, f, t, s in found], .5, 40)]
    return hits, controls, len(shapes)

# ---------------------------------------------------------------- reporting


def callsign(b):
    """Six packed bytes -> callsign, or None if they can't be one."""
    v = int.from_bytes(b, "big"); c = [(v >> (42 - 6 * i)) & 63 for i in range(8)]; s = ""
    for i, n in enumerate(c[:7]):
        if n == 0:
            if any(c[i:7]): return None
            break
        if n > 36: return None
        s += chr(64 + n) if n <= 26 else chr(21 + n)
    if len(s) < 3 or not any(q.isdigit() for q in s) or not any(q.isalpha() for q in s): return None
    return s + (f"-{c[7] & 15}" if c[7] & 15 else "")


def run(x, fs, lv, control=True):
    t0 = time.time(); hits, controls, shapes = search(x, fs, lv, control); t1 = time.time()
    with ThreadPoolExecutor(THREADS) as pool: out = list(pool.map(lambda h: decode(x, fs, h[1], h[2], h[3]), hits))
    frames = []
    for h, r in zip(hits, out):
        if r is None: continue
        body, q, f, t = r
        # rechecked on the refined position; allow for the positions tried there
        sure = q > .6 if h[4] is None else np.exp(-q * q * h[1].marker.sum()) < SURE
        if body or sure: frames.append((1 + q if body else q, h[1], f, t, body))
    kept, seen = [], set()
    for q in merge(frames, .8, 80):                      # strong signals leave weak copies of themselves elsewhere
        key = (q[4], round(q[3])) if q[4] else None
        if key and any((q[4], round(q[3]) + d) in seen for d in (-1, 0, 1)): continue
        seen.add(key); kept.append(q)
    return kept, controls, dict(candidates=len(hits), shapes=shapes, search=t1 - t0, decode=time.time() - t1)


def inject(x, fs, lv, snrs, each, rng, fading=True):
    """Add random frames. SNR in 3 kHz against the band's median noise at that moment, the same rule as datac.inject."""
    import datac
    y, truth, taken = x.copy(), [], []
    for l in lv:
        for snr in snrs:
            for _ in range(each):
                body = rng.bytes(l.bytes - 2); w = resample_poly(modulate(l, body), 2, 3)
                w = resample_poly(np.pad(datac.fade(w, rng) if fading else w, (0, 80)), fs // 8000, 1); n = len(w)
                for _ in range(5000):
                    i, f = int(rng.uniform(.5, len(x) / fs - n / fs - .5) * fs), rng.uniform(-.45, .45) * fs
                    if all(abs(f - g) > 2900 or i > j + m or j > i + n for g, j, m in taken): break
                else: raise RuntimeError("no room for the test frames; use fewer")
                taken.append((f, i, n)); seg = x[i:i + n // fs * fs].reshape(-1, fs // 100)
                noise = np.median(abs(sf.fft(seg, axis=1)) ** 2) / np.log(2) / seg.shape[1] ** 2 * 30
                y[i:i + n] += (np.sqrt(noise * 10 ** (snr / 10)) * w * np.exp(2j * np.pi * (f * np.arange(n) / fs % 1))).astype(np.complex64)
                truth.append((l, snr, f, i / fs, body))
    return y, truth


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("recording"); p.add_argument("--out"); p.add_argument("--seconds", type=float); p.add_argument("--start", type=float, default=0)
    p.add_argument("--levels", help="such as 500/1,2300/5 or 500; default all"); p.add_argument("--no-control", action="store_true")
    p.add_argument("--inject", metavar="SNRS"); p.add_argument("--each", type=int, default=3); p.add_argument("--steady", action="store_true"); p.add_argument("--seed", type=int, default=0)
    a = p.parse_args(); import datac
    lv = [l for bw in LAYOUT for l in levels(bw)]
    if a.levels: want = a.levels.split(","); lv = [l for l in lv if l.name in want or str(l.bw) in want]
    x, fs, centre, _ = datac.load(a.recording); x = x[int(a.start * fs):]
    if a.seconds: x = x[:int(a.seconds * fs)]
    truth = []
    if a.inject: x, truth = inject(x, fs, lv, [float(v) for v in a.inject.split(",")], a.each, np.random.default_rng(a.seed), not a.steady)
    frames, controls, info = run(x, fs, lv, not a.no_control); name = Path(a.recording).stem
    ours = {q[4] for q in truth}; good = [f for f in frames if f[4] and f[4] not in ours]
    print(f"{name}: {len(x) / fs:.0f} s, search {info['search']:.0f} s, decode {info['decode']:.0f} s, {info['candidates']} candidates; "
          f"{info['shapes']} tone shapes, stages {({k: round(v) for k, v in CLOCK.items()})}; checksum passes {len(good)}, control frames {len(controls)}, sync only {sum(f[4] is None for f in frames)}", flush=True)
    got = {f[4] for f in frames}
    for l in lv if truth else []:
        line = []
        for snr in sorted({q[1] for q in truth}):
            mine = [q for q in truth if q[0] is l and q[1] == snr]; line.append(f"{snr:g} dB {sum(q[4] in got for q in mine)}/{len(mine)}")
        print(f"  {l.name:8} {l.kind:4} {l.bytes - 3:5} B {l.seconds:4.1f} s  " + "  ".join(line))
    rows = [dict(kind="data" if b else "sync", hz=round(centre + f), t=round(a.start + t, 2), level=l.name, score=round(s % 1, 2), hex=b.hex() if b else None) for s, l, f, t, b in frames if b not in ours]
    rows += [dict(kind="control", hz=round(centre + f), t=round(a.start + t, 2), family={1: 500, 2: 2300, 3: 2750}[fam], matched=f"{g}/{n}", state=s) for g, n, fam, f, t, s in controls]
    rows.sort(key=lambda r: (r["t"]))
    if a.out: Path(a.out).write_text("".join(json.dumps(r) + "\n" for r in rows))
    if not truth:
        for r in rows:
            b = bytes.fromhex(r.get("hex") or ""); text = "".join(chr(c) if 32 <= c < 127 else "." for c in b)[:70]
            print(f"  {r['t']:7.2f} s {r['hz'] / 1e6:.5f} MHz {r['kind']:7} {r.get('level') or r['family']} {r.get('matched') or r['score']} {callsign(b[:6]) or '' if b else ''} {text}")


if __name__ == "__main__":
    main()
