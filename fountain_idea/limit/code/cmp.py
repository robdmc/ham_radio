"""Airtime without a rule, paired against a reference variant: python cmp.py REF PASSES EVERY FILE..."""
import sys, numpy as np, replay
ref, loops, every = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]); s = replay.load(sys.argv[4:]); never = lambda h: False
for snr in sorted({k[1] for k in s}):
    A = {}
    for k, v in s.items():
        if k[1] == snr and any(r["ok"] for r in v): A.setdefault(k[0], {})[k[2]] = np.mean([replay.play(v, never, loops, every, i) for i in range(every)], 0)
    for name, a in A.items():
        c = sorted(set(a) & set(A.get(ref, {})));
        if c: x, y = np.array([a[i] for i in c]), np.array([A[ref][i] for i in c]); d = x[:, 0] - y[:, 0]; print(f"{snr:6.1f} dB {name:36s} {len(c):3d} pairs: {x[:, 0].mean():6.2f} s vs {y[:, 0].mean():6.2f}, {100 * d.mean() / y[:, 0].mean():+5.1f}% (+-{100 * d.std(ddof=1) / len(c) ** .5 / y[:, 0].mean():.1f}), shorter {np.sum(d < -1e-6)} longer {np.sum(d > 1e-6)}, work {x[:, 1].mean() / y[:, 1].mean():.2f}")
