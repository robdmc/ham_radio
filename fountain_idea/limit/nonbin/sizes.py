"""Round 3: other message sizes. Reads out/sizes.jsonl (limit/bench.py --size S, both modems on the same seeds); the last run of a cell counts.
Prints, per size and cell: airtime of each, percent gain in bit/s of the new code over 8hs2-patient (paired), reads, work a trial."""
import json
from pathlib import Path
import numpy as np
L = {}
for r in map(json.loads, open(Path(__file__).resolve().parent / "out/sizes.jsonl")): L[r["size"], r["channel"], r["snr"], r["modem"].split(":")[-1]] = r
print("| bytes | cell | new code | 8hs2-patient | gain in bit/s | shorter / longer | read | work a trial, new / patient |\n|---|---|---|---|---|---|---|---|")
for size, c, s in sorted({k[:3] for k in L}, key=lambda k: (k[0], k[1] != "awgn", -k[2])):
    a, b = L.get((size, c, s, "nb")), L.get((size, c, s, "8hs2-patient"))
    if not (a and b): continue
    x, y = ({t["seed"]: t["airtime"] for t in q["each"]} for q in (a, b)); k = sorted(set(x) & set(y)); x, y = np.array([x[i] for i in k]), np.array([y[i] for i in k]); g = y.mean() / x.mean()
    print(f"| {size} | {'white' if c == 'awgn' else c} {s:+.0f} dB | {a['mean']:.2f} s | {b['mean']:.2f} s | {100 * (g - 1):+.1f}% ±{100 * np.std(y - g * x, ddof=1) / len(k) ** .5 / x.mean():.1f} | {int(np.sum(x < y - .005))} / {int(np.sum(x > y + .005))} | {a['read']}/{a['trials']}, {b['read']}/{b['trials']} | {a['work']:.1f} / {b['work']:.1f} s |")
