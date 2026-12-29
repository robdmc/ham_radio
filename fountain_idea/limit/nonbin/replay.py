"""The give-up rule and the skipping, replayed on recorded tries. Run the modem with rule="off" and NB_TRACE=file (limit/nonbin/modem.py writes one line per try: time, read or not,
weak-signal loop or not, and (heard, believed, scale) per pass); then  replay.py b1,b3,b5 gain,look skip file...  says for those bars: how many reads the rule would have cut short or
the skipping passed over (harm), and the passes x seconds of listening left, against none. A try's cost is taken as (passes + 2 + 4 if weak) x its seconds."""
import json, sys
bars = tuple(map(float, sys.argv[1].split(","))); still = tuple(map(float, sys.argv[2].split(","))) if sys.argv[2] != "none" else None; skip = float(sys.argv[3]); tot = [0, 0, 0., 0., 0, 0]


def fires(h, c, weak=True):
    """True if the rule gives the try up after pass c (1-based)."""
    b1, b3, b5 = bars
    if h[0][0] < b1 or c == 3 and h[2][0] < b3 or c == 5 and h[4][0] < b5: return True
    return bool(still) and weak and c >= 5 and c > still[1] and h[c - 1][1] < .85 and max(h[c - 1][0] - h[c - 1 - int(still[1])][0], h[c - 1][1] - h[c - 1 - int(still[1])][1]) < still[0]


for f in sys.argv[4:]:
    trials, cur = [], []
    for r in map(json.loads, open(f)):
        if cur and r["t"] <= cur[-1]["t"]: trials.append(cur); cur = []
        cur.append(r)
        if r["ok"]: trials.append(cur); cur = []
    if cur: trials.append(cur)
    cut = late = 0; full = left = 0.; lo = [9, 9, 9]
    for tr in trials:
        wait = 0.
        for r in tr:
            h, t = r["h"], r["t"]; extra = 2 + 4 * r["weak"]; full += (len(h) + extra) * t
            if r["ok"]:
                for i, c in enumerate((1, 3, 5)):
                    if len(h) >= c: lo[i] = min(lo[i], h[c - 1][0])
            if t < wait: late += r["ok"]; continue
            used = next((c for c in range(1, len(h) + (not r["ok"])) if fires(h, c, r["weak"])), len(h)); left += (used + extra) * t; cut += r["ok"] and used < len(h)
            if skip and used <= 3 and used < len(h) + (not r["ok"]): wait = min(t * max(1, {1: bars[0], 3: bars[1]}.get(used, 0) / max(h[used - 1][0], .02)) ** (1 / skip) * .999, t * 1.12)
    print(f"{f.split('/')[-1]}: {len(trials)} trials, reads cut short {cut}, reads passed over {late}, listening left {100 * left / full:.0f}%; least heard in a try that read, at passes 1 / 3 / 5: {lo[0]:.2f} / {lo[1]:.2f} / {lo[2]:.2f}")
    tot[0] += cut; tot[1] += late; tot[2] += left; tot[3] += full; tot[4] += len(trials)
print(f"ALL: {tot[4]} trials, cut short {tot[0]}, passed over {tot[1]}, listening left {100 * tot[2] / max(tot[3], 1e-9):.0f}%")
