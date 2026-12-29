"""The orchestrator's rule on the 16 cells (white noise, measured, moderate, disturbed at -12, -6, 0, +6 dB), seed0 2000: percent gain in bit/s
against 8hs2-patient on the same trials for each plan; the mean over the cells it has; its worst cell. Usage: grid3.py [md] [seed0]"""
import sys, json, glob
import numpy as np
seed0 = next((int(a) for a in sys.argv[1:] if a.isdigit()), 2000); md = "md" in sys.argv; R = {}
for src in ["../bench_runs/baseline.jsonl", "final.jsonl", "tune3.jsonl", "tune.jsonl", "../final/out/grid.jsonl", "grid3.jsonl"]:
    try: lines = open(src).read().splitlines()
    except FileNotFoundError: continue
    for l in lines:
        try: d = json.loads(l)
        except Exception: continue
        if d.get("seed0") == seed0 and "each" in d:
            k = (d["modem"].replace("dense.stream3:patient", "8hs2-patient"), d["channel"], d["snr"])
            if k not in R or d["trials"] >= R[k]["trials"]: R[k] = d      # the longest run of a cell wins; later files win ties
CH = ("awgn", "measured", "moderate", "disturbed"); DB = (-12., -6., 0., 6.); plans = sorted({k[0] for k in R if k[0] != "8hs2-patient" and (k[0].startswith("dense.stream3:") or k[0] in ("final.modem:final", "final.modem:four35", "final.modem:four"))})
air = lambda d, n: np.array([t["airtime"] for t in d["each"][:n]])
if md: print("| plan | cells | mean gain | worst cell | " + " | ".join(f"{'white' if c == 'awgn' else c} {'%+d' % s if s else '0'}" for c in CH for s in DB) + " |\n|---|---|---|---|" + "---|" * 16)
else: print(f"{'plan':24}{'cells':>6}{'mean':>7}{'worst':>7}  " + " ".join(f"{c[:3]}{s:+3.0f}" for c in CH for s in DB))
for p in plans:
    g = []
    for c in CH:
        for s in DB:
            d, b = R.get((p, c, s)), R.get(("8hs2-patient", c, s))
            if d is None or b is None: g.append(None); continue
            n = min(d["trials"], b["trials"]); assert [t["seed"] for t in d["each"][:n]] == [t["seed"] for t in b["each"][:n]]; g.append((100 * (air(b, n).mean() / air(d, n).mean() - 1), n, n - sum(t["read"] for t in d["each"][:n])))
    have = [x[0] for x in g if x]
    if not have: continue
    cell = lambda x: "" if x is None else f"{x[0]:+.1f}" + ("" if x[1] >= 40 else f" ({x[1]})") + ("!" * (x[2] > 0))
    if md: print(f"| `{p}` | {len(have)} | {np.mean(have):+.1f}% | {min(have):+.1f}% | " + " | ".join(cell(x) for x in g) + " |")
    else: print(f"{p[-24:]:24}{len(have):6}{np.mean(have):+7.1f}{min(have):+7.1f}  " + " ".join(f"{x[0]:+6.1f}" if x else "     ." for x in g))
