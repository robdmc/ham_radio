"""Round 5's table: percent gain in bit/s of a shape over `nb` (the 64-valued code on today's 8 phases, limit/nonbin/out/grid.jsonl, modem
nb_const) on the same trials, seed0 2000, and of both over 8hs2-patient; mean over the cells present, worst cell. Usage: grid5.py [md] MODEM ..."""
import sys, json
import numpy as np
md = "md" in sys.argv; plans = [a for a in sys.argv[1:] if a != "md"] or ["shape.kinds:g28"]; R = {}
for src in ["../bench_runs/baseline.jsonl", "../dense/final.jsonl", "../nonbin/out/grid.jsonl", "runs.jsonl"]:
    try: lines = open(src).read().splitlines()
    except FileNotFoundError: continue
    for l in lines:
        try: d = json.loads(l)
        except Exception: continue
        if d.get("seed0") == 2000 and "each" in d:
            k = (d["modem"], d["channel"], d["snr"])
            if k not in R or d["trials"] >= R[k]["trials"]: R[k] = d
CH = ("awgn", "measured", "moderate", "disturbed"); DB = (-12., -6., 0., 6.); air = lambda d, n: np.array([t["airtime"] for t in d["each"][:n]]); NB = "nonbin.modem:nb_const"


def gain(p, ref, c, s):
    d, b = R.get((p, c, s)), R.get((ref, c, s))
    if d is None or b is None: return None
    n = min(d["trials"], b["trials"]); assert [t["seed"] for t in d["each"][:n]] == [t["seed"] for t in b["each"][:n]]; a, a8 = air(d, n), air(b, n); boot = np.random.default_rng(0).integers(0, n, (2000, n))
    return 100 * (a8.mean() / a.mean() - 1), 100 * np.std(a8[boot].mean(1) / a[boot].mean(1)), n, n - sum(t["read"] for t in d["each"][:n]), a.mean(), a8.mean()


for p in plans:
    for ref in (NB, "8hs2-patient"):
        g = {(c, s): gain(p, ref, c, s) for s in DB for c in CH}; have = [v for v in g.values() if v]
        if not have: continue
        m = np.mean([v[0] for v in have]); se = np.sqrt(sum(v[1] ** 2 for v in have)) / len(have); by = [np.mean([g[c, s][0] for c in CH if g[c, s]]) if any(g[c, s] for c in CH) else np.nan for s in DB]
        print(f"{'`' + p + '`' if md else p} against {'`nb`' if ref == NB else '`8hs2-patient`'}: {len(have)} cells, mean {m:+.1f}% (s.e. {se:.1f}), worst {min(v[0] for v in have):+.1f}%; by strength -12 / -6 / 0 / +6 dB: " + " / ".join(f"{v:+.1f}" for v in by) + f"; unread {sum(v[3] for v in have)}")
        if ref == NB:
            for s in DB: print("   " + f"{s:+.0f} dB: " + "   ".join(f"{'white' if c == 'awgn' else c} {g[c, s][0]:+.1f} +-{g[c, s][1]:.1f} ({g[c, s][4]:.2f} s against {g[c, s][5]:.2f}, {g[c, s][2]})" for c in CH if g[c, s]))
