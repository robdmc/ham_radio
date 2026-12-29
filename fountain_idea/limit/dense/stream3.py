"""Whole-stream plans on the integrator's machinery (limit/final/modem.py:Modem, imported untouched): 8 phases filtered, then 4 phases
filtered, then 2 phases, all at 22 samples a symbol (363.6 symbols/s) so one receiver rate (727 Hz) serves every part.
  uv run --with numba --with numpy --with scipy python limit/bench.py --modem dense.stream3:b09_35 --channel awgn --snr=6 --trials 8

Plan(size, plan, through): `plan` as in final.modem (kind, seconds at which the part ends); the 45-tap low-pass covers every part whose
kind is in FILTERED and hands over to the unfiltered samples within two known symbols of the join (as final.modem does for one part);
through=True keeps the filter on to the end (the 2 phases too), so the path the receiver fits never changes.
All factories carry the integrator's receiver: new give-up rule, 16 passes, skipping, weak-signal loop, parity g11.
Names: aTT = 4 filtered until T.T s then 2 phases; bSS_TT = 8 filtered until S.S s, 4 filtered until T.T s, then 2 phases; a trailing f = filter throughout."""
import numpy as np
from scipy.signal import firwin
from final import modem
from final.modem import stream

stream.KINDS["8hs22"] = (8, 22, 11, modem.half_sine, 2)
FIR = firwin(45, .4 * 8000 / 22, fs=8000); FILTERED = ("8hs22", "4hs22"); RECEIVER = dict(rule="ladder", passes=16, skip=4., weak=200., parity="g11")


class Plan(modem.Modem):
    def __init__(self, size, plan, through=False, **k):
        super().__init__(size, 40., plan=plan, **{**RECEIVER, **k}); kinds = [p.kind for p in self.parts]; n = 0
        while n < len(kinds) and kinds[n] in FILTERED: n += 1
        self.filtered = len(kinds) if through else n; self.fir_out = FIR if self.filtered else None
        if self.filtered:                                    # level: the highest filtered peak over long random runs of each filtered kind meets the constant-power level
            rng = np.random.default_rng(1); self.level = 1 / max(abs(np.convolve(stream.wave(kd, rng.integers(0, stream.KINDS[kd][0], 60000)), FIR, "same")).max() for kd in set(kinds[:self.filtered]))

    def send(self, body):
        x = stream.Cpm.send(self, body)
        if not self.filtered: return x
        f = np.convolve(x, FIR, "same") * self.level
        if self.filtered == len(self.parts): return f
        end = self.parts[self.filtered].at; m = np.clip((end + 22 - np.arange(len(x))) / 44, 0, 1); m = m * m * (3 - 2 * m); return f * m + x * (1 - m)


def make(*plan, **k):
    def factory(size): return Plan(size, plan, **k)
    return factory


def _a(t2, **k): return make(("4hs22", t2), ("2rc3s", None), **k)
def _b(t1, t2, **k): return make(("8hs22", t1), ("4hs22", t2), ("2rc3s", None), **k)


def a27(size): return _a(2.7)(size)
def a35(size): return _a(3.5)(size)                           # must equal final.modem:four35
def a45(size): return _a(4.5)(size)
def a35f(size): return _a(3.5, through=True)(size)
def a45f(size): return _a(4.5, through=True)(size)
def b06_35(size): return _b(.6, 3.5)(size)
def b09_35(size): return _b(.9, 3.5)(size)
def b12_35(size): return _b(1.2, 3.5)(size)
def b06_45(size): return _b(.6, 4.5)(size)
def b09_45(size): return _b(.9, 4.5)(size)
def b12_45(size): return _b(1.2, 4.5)(size)
def b09_35f(size): return _b(.9, 3.5, through=True)(size)
def b09_45f(size): return _b(.9, 4.5, through=True)(size)
def b06_45f(size): return _b(.6, 4.5, through=True)(size)
def b12_45f(size): return _b(1.2, 4.5, through=True)(size)
def a99(size): return make(("4hs22", None), rule="off", passes=10, skip=0., weak=0., parity="now")(size)      # must equal dense.modems:g22p4
def patient(size): return modem.patient(size)


def two_s(size): return make(("2rc3s", None))(size)           # 2 phases at 22 samples a symbol (363.6/s) throughout, the integrator's receiver
def two_400(size): return make(("2rc3", None))(size)          # 2 phases at 20 samples a symbol (400/s) throughout, the same receiver
def b06_40(size): return _b(.6, 4.0)(size)
