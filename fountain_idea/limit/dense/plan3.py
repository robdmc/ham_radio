"""The real two-part stream (8 phases filtered until 1.2 s, then 4 phases filtered; dense.modems:s84_12) against today's 8 phases on the
same trials, beside what plan2.py reckoned for it with joins that cost nothing. Usage: plan3.py [md]"""
import sys, json
import numpy as np
R = {}; name = {"8hs2-patient": "8", "dense.modems:g22": "d", "dense.modems:g22p4": "f", "dense.modems:s84_12": "s"}
for src in ("../bench_runs/baseline.jsonl", "final.jsonl"):
    for l in open(src):
        d = json.loads(l)
        if d["seed0"] == 2000 and d["modem"] in name: R[name[d["modem"]], d["channel"], d["snr"]] = d
cells = sorted({k[1:] for k in R if k[0] == "s" and ("8", *k[1:]) in R}, key=lambda c: (("awgn", "measured", "moderate", "disturbed").index(c[0]), c[1])); md = "md" in sys.argv
air = lambda who, c, n: np.array([t["airtime"] for t in R[who, *c]["each"][:n]]); pct = lambda a, b: 100 * (a.mean() / b.mean() - 1)
print("| channel | dB | trials | 8 phases, s | stream, s | bit/s 8 phases | bit/s stream | change (paired s.e.) | reckoned, joins free | unread |\n|---|---|---|---|---|---|---|---|---|---|" if md else f"{'channel':10}{'dB':>4}{'n':>4}{'8 s':>7}{'stream':>8}{'bit/s 8':>8}{'stream':>7}{'change':>8}{'+-':>5}{'reckoned':>9}{'unread':>7}")
for c in cells:
    n = min(R["s", *c]["trials"], R["8", *c]["trials"]); a8, a = air("8", c, n), air("s", c, n); boot = np.random.default_rng(0).integers(0, n, (2000, n)); se = np.std(a8[boot].mean(1) / a[boot].mean(1)) * 100; un = n - sum(t["read"] for t in R["s", *c]["each"][:n]); want = ""
    if ("d", *c) in R and ("f", *c) in R: m = min(n, R["d", *c]["trials"], R["f", *c]["trials"]); ad, af = air("d", c, m), air("f", c, m); want = f"{pct(air('8', c, m), np.where(ad <= 1.2, ad, 1.2 + af * (1 - 1.2 / ad))):+.1f}%"
    print(f"| {'white' if c[0] == 'awgn' else c[0]} | {c[1]:+.0f} | {n} | {a8.mean():.2f} | {a.mean():.2f} | {1024 / a8.mean():.0f} | {1024 / a.mean():.0f} | {pct(a8, a):+.1f}% ({se:.1f}) | {want} | {un} |".replace("| +0 |", "| 0 |") if md else f"{c[0]:10}{c[1]:4.0f}{n:4}{a8.mean():7.2f}{a.mean():8.2f}{1024 / a8.mean():8.0f}{1024 / a.mean():7.0f}{pct(a8, a):+7.1f}%{se:5.1f}{want:>9}{un:7}")
