"""The rule's table for this track's modems: percent gain in bit/s over 8hs2-patient, cell by cell, paired trial by trial on the seeds both ran (as limit/final/grid.py does).
usage: table.py SEED0 results.jsonl name ...   (names: this track's factories; final, final_weak and 8hs2-patient come from limit/bench_runs/baseline.jsonl and limit/final/out/*.jsonl)"""
import json, sys
from pathlib import Path
import numpy as np
here = Path(__file__).resolve().parent; seed0 = int(sys.argv[1]); L = {}
for f in [here.parent / "bench_runs/baseline.jsonl", here.parent / "final/out/grid.jsonl", here.parent / "final/out/tune.jsonl", here / "out/tune.jsonl", Path(sys.argv[2])]:
    if not f.exists(): continue
    for r in map(json.loads, open(f)):
        if not seed0 <= r["seed0"] < seed0 + 40: continue    # runs of the same cell on other seeds of the same forty are joined (the later run of a seed counts)
        k = (r["modem"].split(":")[-1], r["channel"], r["snr"]); e = {t["seed"]: t for t in L.get(k, {"each": []})["each"]}; e.update({t["seed"]: dict(t, work=t.get("work", r["work"])) for t in r["each"]}); e = [e[i] for i in sorted(e)]
        a = np.array([t["airtime"] for t in e]); L[k] = dict(each=e, trials=len(e), read=sum(t["read"] for t in e), mean=a.mean(), se=a.std(ddof=1) / len(a) ** .5 if len(a) > 1 else 0., bps=1024 / a.mean(), work=float(np.mean([t["work"] for t in e])))
RULE = [(c, s) for s in (-12., -6., 0., 6.) for c in ("awgn", "measured", "moderate", "disturbed")]; name = lambda c, s: f"{'white' if c == 'awgn' else c} {s:+.0f}"


def gain(r, b):
    x, y = ({t["seed"]: t["airtime"] for t in q["each"]} for q in (r, b)); k = sorted(set(x) & set(y)); x, y = np.array([x[i] for i in k]), np.array([y[i] for i in k]); g = y.mean() / x.mean(); return 100 * (g - 1), 100 * np.std(y - g * x, ddof=1) / len(k) ** .5 / x.mean(), len(k)


names = sys.argv[3:] + ["final", "final_weak"]
print(f"Percent gain in bit/s over `8hs2-patient`, ± paired standard error [trials paired], seeds from {seed0}\n\n| modem | mean | worst | " + " | ".join(name(c, s) for c, s in RULE) + " |\n|" + "---|" * (3 + len(RULE)))
for n in names:
    g = [gain(L[n, c, s], L["8hs2-patient", c, s]) if (n, c, s) in L and ("8hs2-patient", c, s) in L else None for c, s in RULE]; h = np.array([q for q in g if q])
    if len(h): print(f"| `{n}` | {h[:, 0].mean():+.1f} ±{np.sqrt(np.sum(h[:, 1] ** 2)) / len(h):.1f} ({len(h)} cells) | {h[:, 0].min():+.1f} | " + " | ".join(f"{q[0]:+.1f} ±{q[1]:.1f} [{q[2]}]" if q else "" for q in g) + " |")
print("\n| cell | modem | airtime | bit/s | read | work a trial | against 8hs2-patient (airtime) |\n|---|---|---|---|---|---|---|")
for c, s in [("awgn", -15.), ("awgn", -9.)] + RULE:
    for n in names + ["8hs2-patient"]:
        r = L.get((n, c, s)); b = L.get(("8hs2-patient", c, s))
        if r: print(f"| {name(c, s)} | `{n}` | {r['mean']:.2f} s ±{r['se']:.2f} | {r['bps']:.0f} | {r['read']}/{r['trials']} | {r['work']:.1f} s | {'%+.1f%%' % (-100 * gain(r, b)[0] / (100 + gain(r, b)[0])) if b and n != '8hs2-patient' else ''} |")
