"""The chosen rule on signals it was not tuned on: airtime and work for each rule, passes and step, paired. python check_rule.py FILE..."""
import sys, numpy as np, replay, rules
s = replay.load(sys.argv[1:]); T = {}
for k, v in s.items():
    if any(r["ok"] for r in v): T.setdefault(k[:2], []).append(v)
for g, V in T.items():
    if len(V) < 6: continue
    f = lambda r, l, e: np.array([np.mean([replay.play(t, r, l, e, i) for i in range(e)], 0) for t in V]); b = f(rules.old, 10, 2); print(g, len(V), f"signals; today {b[:, 0].mean():.2f} s")
    for name, a in (("rule off", f(rules.third, 10, 2)), ("new rule", f(rules.new, 10, 2)), ("new, 16 passes", f(rules.new, 16, 2)), ("new, 2.5% steps", f(rules.new, 10, 1)), ("new, both", f(rules.new, 16, 1)), ("off, both", f(rules.third, 16, 1))):
        d = a[:, 0] - b[:, 0]; print(f"   {name:16s} {100 * d.mean() / b[:, 0].mean():+5.1f}% (+-{100 * d.std(ddof=1) / len(d) ** .5 / b[:, 0].mean():.1f}) shorter {np.sum(d < -1e-6)} longer {np.sum(d > 1e-6)}  work x{a[:, 1].mean() / b[:, 1].mean():.2f}")
