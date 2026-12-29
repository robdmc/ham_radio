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
