"""Round 4: the search told how far the fitted path can be trusted, moment by moment. bench: --modem iterate.sure:best
Base: the integrator's `final_weak` (8 phases to 4.5 s, then 2 phases). The change is in the look only (path.py Path.listen, switch `sure`); see CHANGES.md."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import path


def make(sure, **k): return lambda size: path.Path(size, 40., **{**path.FINAL_WEAK, "sure": sure, **k})


final_weak = make(0.)                                        # must equal final.modem:final_weak
k10, k15, k20, k25 = make(1.), make(1.5), make(2.), make(2.5)
best = make(0.)                                              # round 4 verdict: no change adopted; best IS final_weak (TRIALS.md 03:07 on; CHANGES.md)
k20w5 = make(2., surew=.5)
d6 = make(0., damp=.6)                                        # weak-signal loop feeding back x 0.6 instead of x 0.8, nothing else
k20w5d6 = make(2., surew=.5, damp=.6)
