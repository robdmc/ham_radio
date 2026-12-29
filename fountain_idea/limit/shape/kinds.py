"""Round 5: a constant-power 8-phase shape with a LONG pulse read by a search of today's size, in the receiver with the 64-valued code
(limit/nonbin/modem.py and limit/final/stream.py, both imported untouched).
  uv run --with numba --with numpy --with scipy python limit/bench.py --modem shape.kinds:g24 --channel awgn --snr=0 --trials 4

The trick: the SENT glide of a symbol lasts LL symbols (Gaussian, BT 0.23, over 4), but the receiver's table still holds histories of 3
phases (512 for 8 phases): the two tones in the MIDDLE of their glides in the interval looked at. A tone that has just begun (its first
symbol) or is almost done (its last) is left out, i.e. taken at its mean. For that the glide starts `lead` symbols before the symbol's own
interval. Three functions of final/stream.py get a second branch for kinds listed in LONG (area, spliced, table); other kinds are untouched.
"""
from functools import lru_cache
import numpy as np
from scipy.special import erf
from shape import nbmodem as modem          # a snapshot of limit/nonbin/modem.py and nb.py as committed (02596ad): the track is editing its files tonight
from shape.nbmodem import stream

LONG = {}                                                    # kind -> (pulse as a function of time in symbols about its middle, its length in symbols, symbols by which the glide starts early)
_area, _table, _spliced, _wave = stream.area, stream.table, stream.spliced, stream.wave


def gauss(bt):
    k = 2 * np.pi * bt / np.sqrt(2 * np.log(2))
    def f(t): return erf(k * (t + .5)) - erf(k * (t - .5))
    return f


@lru_cache
def long_area(kind): f, LL, lead = LONG[kind]; sps = stream.KINDS[kind][1]; g = f((np.arange(LL * sps) + .5) / sps - LL / 2); return np.cumsum(g / g.sum())


def area(kind): return long_area(kind) if kind in LONG else _area(kind)


def spliced(parts, vs):
    if not any(p.kind in LONG for p in parts): return _spliced(parts, vs)
    end = max(p.at + (len(v) + p.L) * p.sps for p, v in zip(parts, vs)); f = np.zeros(end + 1)
    for p, v in zip(parts, vs):
        a = 2 * ((v - np.r_[0, v[:-1]]) % p.M) - (p.M - 1); x = np.zeros(len(v) * p.sps); x[::p.sps] = a; g = np.convolve(x, np.diff(np.r_[0, area(p.kind)])) * np.pi / p.M
        start = p.at - (LONG[p.kind][2] * p.sps if p.kind in LONG else 0)
        if start < 0: g = g[-start:]; start = 0
        g = g[:len(f) - start]; f[start:start + len(g)] += g
    return np.exp(1j * np.cumsum(f))


def wave(kind, v):
    if kind not in LONG: return _wave(kind, v)
    M, sps, *_ = stream.KINDS[kind]; a = 2 * ((v - np.r_[0, v[:-1]]) % M) - (M - 1); x = np.zeros((len(v) + 1) * sps); x[:len(v) * sps:sps] = a; g = np.diff(np.r_[0, area(kind)]); lead = LONG[kind][2] * sps
    return np.exp(1j * np.pi / M * np.cumsum(np.convolve(x, g)))[lead:lead + len(x)]


@lru_cache
def table(kind):
    if kind not in LONG: return _table(kind)
    M, sps, dec, _, L = stream.KINDS[kind]; q = long_area(kind); lead = LONG[kind][2] * sps; done = lambda n: np.where(n < 0, 0, np.where(n >= len(q), 1, q[np.clip(n, 0, len(q) - 1)])); K = M ** L
    v = np.concatenate([np.zeros((1, K), int), np.array(np.unravel_index(np.arange(K), (M,) * L))]); a = 2 * (np.diff(v, axis=0) % M) - (M - 1); e = stream.EDGE * dec; n = np.arange(-e, sps + e, dec) + dec // 2
    return np.exp(1j * np.pi / M * (sum(a[L - 1 - j][:, None] * done(n + j * sps + lead) for j in range(L)) + (M - 1) * n / sps))


stream.area, stream.spliced, stream.wave, stream.table = area, spliced, wave, table


def add(name, sps, dec, bt, LL=4, lead=1, M=8): f = gauss(bt); stream.KINDS[name] = (M, sps, dec, f, 2); LONG[name] = (f, LL, lead)


add("8g24", 24, 8, .23)                                       # 333.3 symbols/s, receiver at 1000 Hz with 3 samples a symbol (today: 800 Hz, 3 samples): the same search work a symbol
add("8g25", 25, 5, .25)                                       # 320 symbols/s, receiver at 1600 Hz with 5 samples a symbol
add("8g26", 26, 13, .28)                                      # 307.7 symbols/s, receiver at 615 Hz with 2 samples a symbol
def g24(size): return modem.nbm(size, plan=(("8g24", None),), **modem.RULED)
def g25(size): return modem.nbm(size, plan=(("8g25", None),), **modem.RULED)
def g26(size): return modem.nbm(size, plan=(("8g26", None),), **modem.RULED)
def nb(size): return modem.nb(size)


add("8g27", 27, 9, .3)                                        # Gaussian BT 0.3 over 4 symbols, 296.3 symbols/s, receiver at 889 Hz with 3 samples a symbol: on paper the best start for a symbol-at-a-time reading
add("8g28", 28, 7, .32)                                       # 285.7 symbols/s, receiver at 1143 Hz with 4 samples a symbol
def g27(size): return modem.nbm(size, plan=(("8g27", None),), **modem.RULED)
def g28(size): return modem.nbm(size, plan=(("8g28", None),), **modem.RULED)


def g28_off(size): return modem.nbm(size, plan=(("8g28", None),))          # the same, never giving a try up (to tell the shape from the give-up rule)
def nb_off(size): return modem.nbm(size)
