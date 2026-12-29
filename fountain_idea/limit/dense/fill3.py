"""Fill STREAM.md's open slots from the grid (grid3.jsonl and the integrator's grid). Usage: fill3.py"""
import json, subprocess, sys
import numpy as np
R = {}
for src in ["../bench_runs/baseline.jsonl", "final.jsonl", "../final/out/grid.jsonl", "grid3.jsonl"]:
    for l in open(src):
        d = json.loads(l)
        if d.get("seed0") == 2000 and "each" in d:
            k = (d["modem"], d["channel"], d["snr"])
            if k not in R or d["trials"] >= R[k]["trials"]: R[k] = d
CH = ("awgn", "measured", "moderate", "disturbed"); DB = (-12., -6., 0., 6.); air = lambda d, n: np.array([t["airtime"] for t in d["each"][:n]])


def gain(p, c, s):
    d, b = R.get((p, c, s)), R.get(("8hs2-patient", c, s))
    if d is None or b is None: return None
    n = min(d["trials"], b["trials"]); a, a8 = air(d, n), air(b, n); boot = np.random.default_rng(0).integers(0, n, (2000, n)); return 100 * (a8.mean() / a.mean() - 1), 100 * np.std(a8[boot].mean(1) / a[boot].mean(1)), n


def row(p): return {(c, s): gain(p, c, s) for c in CH for s in DB}
def by_db(p): g = row(p); return [np.mean([g[c, s][0] for c in CH if g[c, s]]) if any(g[c, s] for c in CH) else np.nan for s in DB]
def mean(p): g = [v[0] for v in row(p).values() if v]; return np.mean(g), min(g), len(g), np.sqrt(sum(v[1] ** 2 for v in row(p).values() if v)) / len(g)


B, C, A = "final.modem:final", "dense.stream3:b06_45", "dense.stream3:a45"; mb, mc, ma = mean(B), mean(C), mean(A); db, dc, da = by_db(B), by_db(C), by_db(A); f = lambda v: f"{v:+.1f}%"
table = subprocess.run([sys.executable, "grid3.py", "md"], capture_output=True, text=True).stdout
keep = [l for l in table.splitlines() if l.startswith("| plan") or l.startswith("|---") or any(f"`{p}`" in l for p in (B, C, A, "dense.stream3:b09_45", "final.modem:four35"))]
se = "\n".join(f"| `{p}` | " + " | ".join(f"{v[1]:.1f}" if v else "" for v in row(p).values()) + " |" for p in (B, C, A))
s = open("STREAM.md").read()
out = dict(GRIDTABLE="\n".join(keep) + "\n\nPaired standard error of each cell, in points (same order of cells):\n\n| plan | " + " | ".join("" for _ in range(16)) + " |\n|---|" + "---|" * 16 + "\n" + se)
out["MEANS"] = f"| plan | mean of 16 | worst cell | -12 dB | -6 dB | 0 dB | +6 dB |\n|---|---|---|---|---|---|---|\n" + "\n".join(f"| {n} | {f(m[0])} (s.e. {m[3]:.1f}) | {f(m[1])} | " + " | ".join(f(v) for v in d) + " |" for n, m, d in (("the bar: today's 8 phases to 4.5 s, then 2 phases (`final.modem:final`)", mb, db), ("**8 filtered to 0.6 s, 4 filtered to 4.5 s, then 2 phases (`dense.stream3:b06_45`)**", mc, dc), ("4 filtered to 4.5 s, then 2 phases (`dense.stream3:a45`, 24 trials a cell)", ma, da)))
json.dump(dict(bar=mb, chosen=mc, a45=ma, bar_db=db, chosen_db=dc, a45_db=da, cells_chosen={f"{c} {s:+.0f}": v for (c, s), v in row(C).items()}), open("fill3.json", "w"), indent=1, default=float)
print(out["MEANS"]); print(mc, mb)
for k, v in out.items():
    if k in s: s = s.replace(k, v)
open("STREAM.md", "w").write(s)
