"""Round 3: the cheaper settings against round 2's, cell by cell on the same signals (out/cheap.jsonl): airtime, paired change, processor seconds a trial."""
import json
from pathlib import Path
import numpy as np
L = {}
for r in map(json.loads, open(Path(__file__).resolve().parent / "out/cheap.jsonl")): L[r["channel"], r["snr"], r["modem"].split(":")[-1].replace("nb_cheap2", "cheap2").replace("nb_cheap", "cheap").replace("nb_r2", "round2").replace("nb", "cheap")] = r
print("| cell | settings | airtime | against round 2 (paired) | shorter / longer | work a trial | of round 2's |\n|---|---|---|---|---|---|---|")
for c, s in sorted({k[:2] for k in L}, key=lambda k: (k[0] != "awgn", k[1])):
    b = L.get((c, s, "round2"))
    for n in ("round2", "cheap", "cheap2", "cheap_p5", "cheap_p4"):
        a = L.get((c, s, n))
        if not a: continue
        b = b or L.get((c, s, "cheap2")); x, y = ({t["seed"]: t["airtime"] for t in q["each"]} for q in (a, b)); k = sorted(set(x) & set(y)); x, y = np.array([x[i] for i in k]), np.array([y[i] for i in k])
        print(f"| {'white' if c == 'awgn' else c} {s:+.0f} dB | {n} | {a['mean']:.2f} s | {100 * (x.mean() / y.mean() - 1):+.1f}% | {int(np.sum(x < y - .005))} / {int(np.sum(x > y + .005))} | {a['work']:.1f} s | {100 * a['work'] / b['work']:.0f}% |")
