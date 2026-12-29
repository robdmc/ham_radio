"""Per-strength means and worst cell of each plan on the 16 cells (seed0 2000), as in STREAM.md's table. Usage: means4.py PLAN ..."""
import sys, json
import numpy as np
R = {}
for src in ["../bench_runs/baseline.jsonl", "final.jsonl", "../final/out/grid.jsonl", "grid3.jsonl"]:
    for l in open(src):
        d = json.loads(l)
        if d.get("seed0") == 2000 and "each" in d:
            k = (d["modem"], d["channel"], d["snr"])
            if k not in R or d["trials"] >= R[k]["trials"]: R[k] = d
CH = ("awgn", "measured", "moderate", "disturbed"); DB = (-12., -6., 0., 6.); air = lambda d, n: np.array([t["airtime"] for t in d["each"][:n]])
for p in sys.argv[1:]:
    g = {}
    for c in CH:
        for s in DB:
            d, b = R.get((p, c, s)), R.get(("8hs2-patient", c, s))
            if d and b: n = min(d["trials"], b["trials"]); a, a8 = air(d, n), air(b, n); boot = np.random.default_rng(0).integers(0, n, (2000, n)); g[c, s] = (100 * (a8.mean() / a.mean() - 1), 100 * np.std(a8[boot].mean(1) / a[boot].mean(1)), n)
    if not g: continue
    v = [x[0] for x in g.values()]; se = np.sqrt(sum(x[1] ** 2 for x in g.values())) / max(len(g), 1)
    print(f"{p:26} cells {len(g):2}  mean {np.mean(v):+.1f}% (s.e. {se:.1f})  worst {min(v):+.1f}%  by strength: " + "  ".join(f"{s:+.0f} dB {np.mean([g[c, s][0] for c in CH if (c, s) in g]):+.1f} ({sum((c, s) in g for c in CH)})" if any((c, s) in g for c in CH) else f"{s:+.0f} dB  -" for s in DB)
          + "   trials " + "/".join(sorted({str(x[2]) for x in g.values()})))
