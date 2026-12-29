"""The same reckoning as plan.py with the 4-phase filtered shape in it. From the measured airtimes on the SAME trials (seed0 2000) of
  8 = 8hs2-patient (today's signal), d = dense.modems:g22 (8 phases through the filter), f = dense.modems:g22p4 (4 phases through the filter),
print the paired comparison of f against 8, and the airtime of 'd for T seconds, then f' against 8 throughout (each part at its own
steady pace, no join loss: a trial needing a_d s of d or a_f s of f needs T + a_f * (1 - T / a_d) s, or a_d if that is under T).
Usage: plan2.py [md]"""
import sys, json
import numpy as np
R = {}; name = {"8hs2-patient": "8", "dense.modems:g22": "d", "dense.modems:g22p4": "f"}
for src in ("../bench_runs/baseline.jsonl", "final.jsonl"):
    for l in open(src):
        d = json.loads(l)
        if d["seed0"] == 2000 and d["modem"] in name: R[name[d["modem"]], d["channel"], d["snr"]] = d
cells = sorted({k[1:] for k in R if k[0] == "f" and ("8", *k[1:]) in R}, key=lambda c: (("awgn", "measured", "moderate", "disturbed").index(c[0]), c[1])); TS = (0, 1.0, 1.2, 1.4, 1.9); md = "md" in sys.argv
air = lambda who, c, n: np.array([t["airtime"] for t in R[who, *c]["each"][:n]]); pct = lambda a, b: 100 * (a.mean() / b.mean() - 1)
if md: print("| channel | dB | trials | 8 phases, s | 4 phases filtered, s | bit/s 8 phases | bit/s 4 filtered | change (paired s.e.) | 8 filtered 1.0 s, then 4 filtered | 1.2 s | 1.4 s | 1.9 s |\n|---|---|---|---|---|---|---|---|---|---|---|---|")
else: print(f"{'channel':10}{'dB':>4}{'n':>4}{'8 s':>7}{'4f s':>7}{'8f s':>7}{'bit/s 8':>8}{'4f':>6}{'change':>8}{'+-':>5}{'unread':>7}   8 filtered for T s then 4 filtered, change against 8 phases %: " + " ".join(f"{t:>5}" for t in TS))
for c in cells:
    n = min(R["f", *c]["trials"], R["8", *c]["trials"], R.get(("d", *c), {"trials": 999})["trials"]); a8, af = air("8", c, n), air("f", c, n); ad = air("d", c, n) if ("d", *c) in R else None
    boot = np.random.default_rng(0).integers(0, n, (2000, n)); se = np.std(a8[boot].mean(1) / af[boot].mean(1)) * 100; mix = lambda T: af if T == 0 else np.where(ad <= T, ad, T + af * (1 - T / ad)); un = n - sum(t["read"] for t in R["f", *c]["each"][:n])
    if md: print(f"| {'white' if c[0] == 'awgn' else c[0]} | {c[1]:+.0f} | {n} | {a8.mean():.2f} | {af.mean():.2f} | {1024 / a8.mean():.0f} | {1024 / af.mean():.0f} | {pct(a8, af):+.1f}% ({se:.1f}) | ".replace("| +0 |", "| 0 |") + " | ".join(f"{pct(a8, mix(T)):+.1f}%" if ad is not None else "" for T in TS[1:]) + " |")
    else: print(f"{c[0]:10}{c[1]:4.0f}{n:4}{a8.mean():7.2f}{af.mean():7.2f}{ad.mean() if ad is not None else np.nan:7.2f}{1024 / a8.mean():8.0f}{1024 / af.mean():6.0f}{pct(a8, af):+7.1f}%{se:5.1f}{un:7}" + " " * 58 + " ".join(f"{pct(a8, mix(T)):+5.1f}" if ad is not None or T == 0 else "    -" for T in TS))
