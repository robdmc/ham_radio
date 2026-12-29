"""Best trade of airtime against work over a family of rules, on recorded traces: python search_rules.py PASSES EVERY FILE..."""
import sys, itertools, numpy as np, replay, rules
loops, every = int(sys.argv[1]), int(sys.argv[2]); s = replay.load(sys.argv[3:]); T = {}
for k, v in s.items():
    if any(r["ok"] for r in v): T.setdefault(k[:2], []).append(v)
T = {g: v for g, v in T.items() if len(v) > 5}; run = lambda r, t, l=loops, e=every: np.mean([replay.play(t, r, l, e, i) for i in range(e)], 0)
base = {g: np.array([run(rules.third, t) for t in v]).mean(0) for g, v in T.items()}; R = {("old",): rules.old, ("off",): rules.third}
for p in itertools.product((0, .3, .4, .45, .5), (.5, .7, .8, .85, .9), (0, .9, 1, 1.05), (-9, .02, .04, .07), (2, 3, 4)): R[p] = rules.ladder(*p)
rows = []
for n, r in R.items(): z = [np.array([run(r, t) for t in v]).mean(0) / base[g] for g, v in T.items()]; rows.append((np.mean([q[0] for q in z]), np.mean([q[1] for q in z]), n, z))
rows.sort(key=lambda r: r[1]); best = 9; print([(g, len(v)) for g, v in T.items()], "airtime and work against thrifty off")
for a, w, n, z in rows:
    if a < best - 3e-4 or n in (("old",), ("off",)): best = min(a, best); print(n, f"{a:.3f} {w:.2f} :", *(f"{q[0]:.3f} {q[1]:.2f} |" for q in z))
