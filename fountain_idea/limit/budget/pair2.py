"""Receiver changes against the receiver with the give-up rule off, paired by seed: airtime saved, % of its mean."""
import json, numpy as np
A = {}
for f in ("run.jsonl", "fix.jsonl"):
    for t in map(json.loads, open(f)): A.setdefault((t["channel"], t["snr"]), {}).setdefault(t["variant"], {})[t["seed"]] = t["airtime"]
for r in map(json.loads, open("../bench_runs/baseline.jsonl")):
    if r["seed0"] == 2000 and r["modem"] == "8hs2-patient":
        for t in r["each"]: A.setdefault((r["channel"], r["snr"]), {}).setdefault("patient", {})[t["seed"]] = t["airtime"]
for (c, s), d in sorted(A.items()):
    for v, x in d.items():
        q = sorted(set(x) & set(d["patient"]))
        if v == "patient" or len(q) < 20: continue
        p, a = (np.array([y[i] for i in q]) for y in (d["patient"], x)); e = p - a; print(f"{c:9} {s:4.0f} {v:16} n={len(q)} {1024 / p.mean():.0f} -> {1024 / a.mean():.0f} bit/s, airtime saved {100 * e.mean() / p.mean():+.1f} +-{100 * e.std(ddof=1) / len(e) ** .5 / p.mean():.1f}%")
