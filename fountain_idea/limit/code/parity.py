"""Real parity (joined) against repeats (joined5), paired, from the benchmark files."""
import json, numpy as np
R = {}
for f in ("out/bench.jsonl", "out/bench5000.jsonl"):
    for r in map(json.loads, open(f)):
        for t in r["each"]: R.setdefault((r["modem"], r["channel"], r["snr"]), {})[t["seed"]] = t["airtime"]
for s in (-15., -12.):
    a, b = (R[f"codemodems:{m}", "awgn", s] for m in ("joined", "joined5"))
    for lo, hi in ((2000, 2040), (5000, 5040), (0, 9999)):
        c = [k for k in a if k in b and lo <= k < hi]
        if c: d = np.array([a[k] - b[k] for k in c]); m = np.mean([b[k] for k in c]); print(s, (lo, hi), len(c), f"{m + d.mean():.2f} against {m:.2f}: {100 * d.mean() / m:+.1f}% +-{100 * d.std(ddof=1) / len(d) ** .5 / m:.1f}, shorter {np.sum(d < -.01)} longer {np.sum(d > .01)}")
