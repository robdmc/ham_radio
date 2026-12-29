"""Where the listening goes under a rule, from recorded tries (rule off, NB_TRACE): listens x seconds by kind of try. usage: cost.py b1,b3,b5 gain,look skip file..."""
import json, sys
import numpy as np
bars = tuple(map(float, sys.argv[1].split(","))); still = tuple(map(float, sys.argv[2].split(","))); skip = float(sys.argv[3])
def fires(h, c, weak):
    b1, b3, b5 = bars
    if h[0][0] < b1 or c == 3 and h[2][0] < b3 or c == 5 and h[4][0] < b5: return True
    return weak and c >= 5 and c > still[1] and h[c - 1][1] < .85 and max(h[c - 1][0] - h[c - 1 - int(still[1])][0], h[c - 1][1] - h[c - 1 - int(still[1])][1]) < still[0]
for f in sys.argv[4:]:
    trials, cur = [], []
    for r in map(json.loads, open(f)):
        if cur and r["t"] <= cur[-1]["t"]: trials.append(cur); cur = []
        cur.append(r)
        if r["ok"]: trials.append(cur); cur = []
    trials = [t for t in trials if len(t) > 1 or not t[0]["ok"]]      # drop the benchmark's second decode of a read
    kinds = dict(bar1=0., bar35=0., still=0., full=0., read=0., skipped=0.); n = dict.fromkeys(kinds, 0); readpass = []; fullbel = []
    for tr in trials:
        wait = 0.
        for r in tr:
            h, t, w = r["h"], r["t"], r["weak"]
            if t < wait: n["skipped"] += 1; continue
            used = next((c for c in range(1, len(h) + (not r["ok"])) if fires(h, c, w)), len(h)); cost = (3 + 4 * w + used - 1) * t
            if r["ok"] and used == len(h): k = "read"; readpass.append(len(h))
            elif used == 1: k = "bar1"
            elif used in (3, 5) and (h[used - 1][0] < bars[1] if used == 3 else h[4][0] < bars[2]): k = "bar35"
            elif used < len(h): k = "still"
            else: k = "full"; fullbel.append((round(max(e[1] for e in h[:12]), 2), round(h[-1][1], 2)))
            kinds[k] += cost; n[k] += 1
            if skip and used <= 3 and used < len(h) + (not r["ok"]): wait = min(t * max(1, {1: bars[0], 3: bars[1]}.get(used, 0) / max(h[used - 1][0], .02)) ** (1 / skip) * .999, t * 1.12)
    tot = sum(kinds.values()); print(f"{f.split('/')[-1]}: {len(trials)} receptions, {tot / len(trials):.0f} listen-seconds each: " + ", ".join(f"{k} {100 * v / tot:.0f}% ({n[k]})" for k, v in kinds.items()) + f"; reads at pass {sorted(readpass)}; full-length failures (most believed by pass 12, at the end): {fullbel[:12]}")
