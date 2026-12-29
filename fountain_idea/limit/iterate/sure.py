"""Round 4: the search told how far the fitted path can be trusted, moment by moment. bench: --modem iterate.sure:best
Base: the integrator's `final_weak` (8 phases to 4.5 s, then 2 phases). The change is in the look only (path.py Path.listen, switch `sure`); see CHANGES.md."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import path


def make(sure, **k): return lambda size: path.Path(size, 40., **{**path.FINAL_WEAK, "sure": sure, **k})


final_weak = make(0.)                                        # must equal final.modem:final_weak
k10, k15, k20, k25 = make(1.), make(1.5), make(2.), make(2.5)
best = make(2.)
