"""Paired table from run.jsonl, ../bench_runs/baseline.jsonl and ideal.jsonl: bit/s = 1024 / mean airtime on the seeds every column has."""
import json, numpy as np
A = {}
for t in map(json.loads, open("run.jsonl")): A.setdefault((t["channel"], t["snr"]), {}).setdefault(t["variant"], {})[t["seed"]] = t["airtime"]
for r in map(json.loads, open("../bench_runs/baseline.jsonl")):
    if r["seed0"] == 2000:
        for t in r["each"]: A.setdefault((r["channel"], r["snr"]), {}).setdefault({"8hs2": "shipped", "8hs2-patient": "patient"}[r["modem"]], {})[t["seed"]] = t["airtime"]
for t in map(json.loads, open("ideal.jsonl")):
    for k, v in zip(("i_shannon", "i_whole", "i_paid", "i_bitwise"), t["air"]): A.setdefault((t["channel"], t["snr"]), {}).setdefault(k, {})[t["seed"]] = v
order = "i_shannon i_whole i_paid i_bitwise genie known finish finish_genie start tuned patient shipped".split()
for s in (-12., -6., 0.):
    for c in ("awgn", "measured", "moderate", "disturbed"):
        d = A[c, s]; col = [k for k in order if len(d.get(k, {})) >= 20]; seeds = sorted(set.intersection(*(set(d[k]) for k in col))); p = np.array([d["patient"][q] for q in seeds]) if "patient" in d else None; out = []
        for k in col:
            a = np.array([d[k][q] for q in seeds]); x = f"{k} {1024 / a.mean():.0f}"
            if p is not None and k in ("genie", "known", "finish", "start", "tuned", "shipped"): e = p - a; x += f" ({100 * e.mean() / p.mean():+.1f}+-{100 * e.std(ddof=1) / len(e) ** .5 / p.mean():.1f}%, med {100 * np.median(e / p):+.0f}%)"
            out.append(x)
        print(f"{c} {s:g} n={len(seeds)}: " + " | ".join(out))
