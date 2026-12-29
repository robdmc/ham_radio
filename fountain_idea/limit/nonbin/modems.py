"""Modems for limit/bench.py: --modem nonbin.modems:nb64 (run from the project root)."""
import sys
from pathlib import Path
here = Path(__file__).resolve().parent; sys.path[:0] = [str(here), str(here.parent / "code"), str(here.parents[1] / "explore")]
import lowcode as lc, rx


def turbo(size): return lc.Cpm(size, 40., variant="g11", rule=None, loops=16, weakfix=.25)     # the turbo code with real parity, weak-signal loop under .25, no give-up rule, 5% steps
def turbo5(size): return lc.Cpm(size, 40., variant="now", rule=None, loops=16, weakfix=.25)    # the same with today's repeats
def nb64(size): return rx.NbCpm(size, 40., g=2, loops=16)                                      # 64-valued code, pairs of 8-phase symbols, same loop, no rule
def nb64plain(size): return rx.NbCpm(size, 40., g=2, loops=16, scale=False)                    # no scaling of the likelihoods
def nb512(size): return rx.NbCpm(size, 40., g=3, loops=16)                                     # 512 values, three 8-phase symbols
def turbo_f(size): return lc.Cpm(size, 40., variant="g11", rule=None, loops=16, weakfix=.25, step=1.025)     # as turbo, 2.5% steps
def nb64_f(size): return rx.NbCpm(size, 40., g=2, loops=16, step=1.025)                                       # as nb64, 2.5% steps
def nb64_r(size): return rx.NbCpm(size, 40., g=2, loops=16, step=1.025, rounds=12)                            # 12 decoder rounds a pass instead of 4
def nb64_p(size): return rx.NbCpm(size, 40., g=2, loops=30, step=1.025, rounds=12, weak=0.)                   # never the weak-signal loop, 30 passes


def _steady():
    """Diagnostic only (a cheat on fading paths): the fitted path is replaced by its average over the signal, i.e. the receiver is told the path is steady."""
    import cpm, numpy as np
    if getattr(cpm, "_steady", False): return
    orig = cpm.fit_path
    def fit(y, S, w, power, R): H = orig(y, S, w, power, R); return np.broadcast_to(H.mean(0), H.shape).copy()
    cpm.fit_path = fit; cpm._steady = True
def turbo_g(size): _steady(); return turbo_f(size)
def nb64_g(size): _steady(); return nb64_f(size)
def nb64_w(size): return rx.NbCpm(size, 40., g=2, loops=16, step=1.025, weakmost=40)                         # weak-signal loop judged on the scaled likelihoods (as the turbo receiver does), up to 40 passes in it
def nb64_w20(size): return rx.NbCpm(size, 40., g=2, loops=16, step=1.025, weakmost=20)                       # the same, 20 passes as the turbo receiver
def nb12(size): return rx.NbCpm(size, 40., g=2, loops=24, step=1.025, weakmost=40, rounds=8, base=12)       # the nested family (checks on 12 symbols split down to 3): one stream for strong and weak listeners
