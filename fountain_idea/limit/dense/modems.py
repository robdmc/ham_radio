"""Factories for limit/bench.py: dense shapes for the strong-signal opening, in the receiver as built (explore/cpm.py, untouched).
  uv run --with numba --with numpy --with scipy python limit/bench.py --modem dense.modems:f22 --channel awgn --snr=0,6 --trials 8

fNN  : today's 8 phases and half-sine pulse at NN samples a symbol, then a 2-symbol Hamming low-pass (cut-off 0.45 symbol rates) on the
       sent samples. The receiver is told nothing about the filter: its path fit (five copies, one receiver sample apart) takes it for an echo.
fNNw : the same with the search widened from 512 to 4096 histories (the pulse declared 3 symbols long, the glide in the middle two).
"""
import numpy as np
from scipy.signal import firwin


def hs(t): return np.where(abs(t) < 1, np.cos(np.pi * t / 2), 0)


class Filtered:
    """A constant-power modem whose sent samples pass a short symmetric low-pass filter (no delay). Receiving is the inner modem's."""
    def __init__(self, inner, fir): self.inner, self.fir = inner, fir
    def send(self, body): return np.convolve(self.inner.send(body), self.fir, "same")
    def receive(self, y, since=0.): return self.inner.receive(y, since)


def low(sps, symbols=2, cut=.45): return firwin(symbols * sps + 1, cut * 8000 / sps, fs=8000)


def make(size, name, spec, fir=None, **k):
    import cpm; cpm.KINDS[name] = spec; m = cpm.Cpm(size, 40., kind=name, padding=False, thrifty=False, **k); return m if fir is None else Filtered(m, fir)


def f22(size): return make(size, "8hs22", (8, 22, 11, hs, 2), low(22))
def f22w(size): return make(size, "8hs22w", (8, 22, 11, hs, 3), low(22))
def f24(size): return make(size, "8hs24", (8, 24, 8, hs, 2), low(24))
def f24w(size): return make(size, "8hs24w", (8, 24, 8, hs, 3), low(24))
def raw22(size): return make(size, "8hs22", (8, 22, 11, hs, 2))             # no filter: 676 Hz wide, NOT legal; shows what the symbol rate alone does
def p16(size): return make(size, "16hs2", (16, 30, 10, hs, 2))               # 16 phases, today's pulse and rate (4096 histories)


def rect(t): return np.where(abs(t) < .5, 1., 0)


# cut-off 0.40 symbol rates: 485 / 496 / 496 Hz by density at the three resolutions (exactly today's readings), 398 Hz by total power, ripple 0.86 dB
def g22(size): return make(size, "8hs22", (8, 22, 11, hs, 2), low(22, 2, .4))
def g22w(size): return make(size, "8hs22w", (8, 22, 11, hs, 3), low(22, 2, .4))
def g22n(size): return make(size, "8hs22", (8, 22, 11, hs, 2), low(22, 2, .35))          # 489 Hz, ripple 0.92 dB
def r25(size): return make(size, "8rec25", (8, 25, 5, rect, 2), low(25, 2, .45))          # rectangular glide in the middle of a 2-symbol window, 320 symbols/s, 496 Hz, ripple 1.10 dB
def g22p16(size): return make(size, "16hs22", (16, 22, 11, hs, 2), low(22, 2, .35))       # 16 phases through the same filter (4096 histories), 489 Hz, ripple 0.93 dB


# the receiver KNOWS the filter (limit/dense/cpmf.py: the filter is in its table of histories, the five path copies stay free for the channel)
def known(size, name, spec, fir, **k):
    from dense import cpmf; cpmf.KINDS[name] = spec; cpmf.FILTERS[name] = fir; return cpmf.Cpm(size, 40., kind=name, padding=False, thrifty=False, **k)


def k22(size): return known(size, "8hs22f", (8, 22, 11, hs, 2), low(22, 2, .4))            # the candidate: 363.6 symbols/s, 496 Hz, ripple 0.86 dB, 512 histories
def k22w(size): return known(size, "8hs22fw", (8, 22, 11, hs, 3), low(22, 2, .4))          # 4096 histories
def k25r(size): return known(size, "8rec25f", (8, 25, 5, rect, 2), low(25, 2, .45))        # rectangular glide, 320 symbols/s
def k22p16(size): return known(size, "16hs22f", (16, 22, 11, hs, 2), low(22, 2, .35))      # 16 phases, 4096 histories


# 24 samples a symbol (333.3 symbols/s), cut-off 0.60: 485 / 489 / 491 Hz by density, 387-390 Hz by total power, ripple 0.60 dB; receiver at 1000 Hz, 3 samples a symbol as today
def g24(size): return make(size, "8hs24", (8, 24, 8, hs, 2), low(24, 2, .6))
def k24(size): return known(size, "8hs24f", (8, 24, 8, hs, 2), low(24, 2, .6))


# 4 phases through the same filter: on paper the better one-pass reading from -6 to 0 dB (+3 / +7 / +6%), a loss above +3 dB; 64 histories
def g22p4(size): return make(size, "4hs22", (4, 22, 11, hs, 2), low(22, 2, .4))


# real streams of two filtered parts, on the splice track's machinery (limit/splice/cpms.py, untouched; kinds added at run time, filter on the sent samples)
def stream(size, *plan, fir=None):
    from splice import cpms; cpms.KINDS["8hs22"] = (8, 22, 11, hs, 2); cpms.KINDS["4hs22"] = (4, 22, 11, hs, 2); cpms.ALIKE.setdefault(4, (0, 3, 1, 1, 1)); return Filtered(cpms.Cpm(size, 40., plan=plan), low(22, 2, .4) if fir is None else fir)


def s84_10(size): return stream(size, ("8hs22", 1.0), ("4hs22", None))       # 8 phases filtered until 1.0 s, then 4 phases filtered
def s84_12(size): return stream(size, ("8hs22", 1.2), ("4hs22", None))
def s84_14(size): return stream(size, ("8hs22", 1.4), ("4hs22", None))
def s8(size): return stream(size, ("8hs22", None))                           # must equal g22, trial by trial
def s4(size): return stream(size, ("4hs22", None))                           # must equal g22p4
