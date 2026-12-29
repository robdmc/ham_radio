"""Round 3: the cheaper rule, replayed on tries recorded with the rule off (NB_TRACE). A try stops after pass c if a bar fails (passes 1, 3, 5), or if neither what is heard nor what is
believed has made a new high (by `gain`) in the last `look` passes while the belief is under `ceil`; the weak-signal loop and the plain loop have their own (gain, look, ceil).
After a failed try that ended believing under `low`, the next try is passed over. Cost of a try: (3 + 4 if weak + passes - 1) listens x its seconds.
usage: replay2.py b1,b3,b5 weak:gain,look,ceil plain:gain,look,ceil low file..."""
import json, sys
import numpy as np
import os
WB = tuple(map(float, os.environ["WBARS"].split(","))) if os.environ.get("WBARS") else None
bars = tuple(map(float, sys.argv[1].split(","))); W = tuple(map(float, sys.argv[2].split(","))); P = tuple(map(float, sys.argv[3].split(","))) if sys.argv[3] != "none" else None; low = float(sys.argv[4])


def stops(h, c, weak):
    b1, b3, b5 = WB if weak and WB else bars
    if h[0][0] < b1 or c == 3 and h[2][0] < b3 or c == 5 and h[4][0] < b5: return True
    r = W if weak else P
    if not r: return False
    g, L, ceil = r; L = int(L)
    if c <= L or c < 5: return False
    a = np.array(h[:c]); return a[-L:, 1].max() < ceil and a[-L:, 0].max() - a[:-L, 0].max() < g and a[-L:, 1].max() - a[:-L, 1].max() < g


tot = np.zeros(4); out = []
for f in sys.argv[5:]:
    trials, cur = [], []
    for r in map(json.loads, open(f)):
        if cur and r["t"] <= cur[-1]["t"]: trials.append(cur); cur = []
        cur.append(r)
        if r["ok"]: trials.append(cur); cur = []
    trials = [t for t in trials if len(t) > 1 or not t[0]["ok"]]; cut = late = 0; base = left = 0.
    for tr in trials:
        wait = 0.; wait0 = 0.
        for r in tr:
            h, t, w = r["h"], r["t"], r["weak"]
            # as run in round 2 (bars .5 .65 .75, standstill .02 over 6 in the weak loop, skipping by the bars)
            if t >= wait0:
                u0 = next((c for c in range(1, len(h) + (not r["ok"])) if h[0][0] < .5 or c == 3 and h[2][0] < .65 or c == 5 and h[4][0] < .75 or w and c >= 5 and c > 6 and h[c - 1][1] < .85 and max(h[c - 1][0] - h[c - 7][0], h[c - 1][1] - h[c - 7][1]) < .02), len(h)); base += (3 + 4 * w + u0 - 1) * t
                if u0 <= 3 and u0 < len(h) + (not r["ok"]): wait0 = min(t * max(1, {1: .5, 3: .65}.get(u0, 0) / max(h[u0 - 1][0], .02)) ** .25 * .999, t * 1.12)
            if t < wait: late += r["ok"]; continue
            used = next((c for c in range(1, len(h) + (not r["ok"])) if stops(h, c, w)), len(h)); left += (3 + 4 * w + used - 1) * t; cut += r["ok"] and used < len(h)
            if used < len(h) + (not r["ok"]) or not r["ok"]:
                bb = WB if w and WB else bars
                if used <= 3: wait = min(t * max(1, {1: bb[0], 3: bb[1]}.get(used, 0) / max(h[used - 1][0], .02)) ** .25 * .999, t * 1.12)
                if low and h[used - 1][1] < low: wait = max(wait, t * 1.06)
    out.append(f"{f.split('/')[-1].replace('.jsonl', '')} {len(trials)} rec: cut {cut} late {late} cost {100 * left / base:.0f}%"); tot += cut, late, left, base
print(f"cut {tot[0]:.0f} late {tot[1]:.0f} cost {100 * tot[2] / tot[3]:.0f}% of round 2 | " + "; ".join(out))
