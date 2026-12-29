"""Benchmark results of this track, paired trial by trial with bench_runs/baseline.jsonl (same seeds)."""
import json, numpy as np
L = lambda f: {(r["modem"], r["channel"], r["snr"]): r for r in map(json.loads, open(f)) if r["trials"] == 40 and r["seed0"] == 2000}
B = L("../bench_runs/baseline.jsonl"); R = L("out/bench.jsonl"); at = lambda r: {t["seed"]: t["airtime"] for t in r["each"]}
for (m, c, s), r in sorted(R.items(), key=lambda q: (q[0][1] != "awgn", q[0][1], q[0][2])):
    b = B.get(("8hs2", c, s)); p = B.get(("8hs2-patient", c, s))
    if not b: continue
    x, y = at(r), at(b); d = np.array([x[k] - y[k] for k in y if k in x]); e = d.std(ddof=1) / len(d) ** .5
    print(f"{c:9s} {s:5.0f} {m.split(':')[1]:8s} {r['mean']:6.2f} s, today {b['mean']:6.2f}: {100 * d.mean() / b['mean']:+5.1f}% (+-{100 * e / b['mean']:.1f}) shorter {np.sum(d < -.01)} longer {np.sum(d > .01)}, read {r['read']} (today {b['read']}), rule off {p['mean'] if p else float('nan'):.2f}; work {r['work']:.1f} s, today {b['work']:.1f}")
