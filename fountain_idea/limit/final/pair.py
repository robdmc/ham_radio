"""One modem against another, cell by cell, paired by seed, as percent gain in bit/s, with the mean over the cells. python limit/final/pair.py MODEM REF FILE... (names without the module; files are searched in order, all runs of a cell pooled)"""
import json, sys, numpy as np
A = {}
for f in sys.argv[3:]:
    for r in map(json.loads, open(f)): A.setdefault((r["modem"].split(":")[-1], r["channel"], r["snr"]), {}).update({t["seed"]: (t["airtime"], t["read"]) for t in r["each"]})
G = []
for (m, c, s), a in sorted(A.items(), key=lambda q: (q[0][2], q[0][1])):
    b = A.get((sys.argv[2], c, s), {}); k = sorted(set(a) & set(b))
    if m != sys.argv[1] or len(k) < 6: continue
    x, y = np.array([a[i][0] for i in k]), np.array([b[i][0] for i in k]); g = y.mean() / x.mean(); e = 100 * np.std(y - g * x, ddof=1) / len(k) ** .5 / x.mean(); G.append((100 * (g - 1), e))
    print(f"{c:9s} {s:4.0f} dB {len(k):3d} pairs {x.mean():6.2f} s, {y.mean():6.2f}: {100 * (g - 1):+5.1f}% ±{e:.1f} ({np.sum(x < y - .01)}/{np.sum(x > y + .01)}) unread {sum(not a[i][1] for i in k)}, {sum(not b[i][1] for i in k)}")
G = np.array(G); print(f"mean of {len(G)} cells {G[:, 0].mean():+.2f}% ±{np.sqrt(np.sum(G[:, 1] ** 2)) / len(G):.2f}, worst {G[:, 0].min():+.1f}%")
