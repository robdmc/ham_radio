"""Skipping tries that cannot work: after a try whose third pass heard hx < .85 of the message, wait until hx, growing as t^g, could have reached it. python skip.py PASSES FILE..."""
import sys, numpy as np, replay, rules
loops = int(sys.argv[1]); s = replay.load(sys.argv[2:]); T = {}
for k, v in s.items():
    if any(r["ok"] for r in v): T.setdefault(k[:2], []).append(v)


def play(tries, rule, loops, base, g, need=.85):
    """base: steps of 2.5% between tries when nothing says to wait longer. -> airtime, work, tries"""
    work = i = n = 0
    while i < len(tries):
        r = tries[i]; h = r["trace"][:loops]; stop = next((j + 1 for j in range(len(h)) if not (r["ok"] and j == len(r["trace"]) - 1) and rule(h[:j + 1])), None); work += (2 + (stop or len(h))) * r["t"]; n += 1
        if r["ok"] and stop is None and len(h) == len(r["trace"]): return r["t"], work, n
        hop = base
        if g and stop and stop <= 3: a = h[min(stop, 3) - 1][0]; goal = need if stop == 3 else rule_first; hop = max(base, int(np.floor(np.log(max(goal / a, 1)) / g / np.log(1.025))))
        i += hop
    return tries[-1]["t"] * 1.05, work, n


rule_first = .45
if __name__ == "__main__":
    for grp, V in T.items():
        if len(V) < 6: continue
        lo = [(np.log(b["trace"][q][0] / a["trace"][q][0]) / np.log(b["t"] / a["t"])) for v in V for a, b in zip(v, v[4:]) for q in (2,) if len(a["trace"]) > q and len(b["trace"]) > q]; print(grp, len(V), "growth power of hx at pass 3: median %.1f, tenth %.1f, ninetieth %.1f" % tuple(np.percentile(lo, (50, 10, 90))))
        b = np.mean([play(v, rules.old, 10, 2, 0) for v in V], 0)
        for name, a in [("today", (rules.old, 10, 2, 0)), ("new, 5%", (rules.new, loops, 2, 0)), ("new, 2.5%", (rules.new, loops, 1, 0))] + [(f"new, {2.5 * st}%, skip g={g}", (rules.new, loops, st, g)) for st in (1, 2) for g in (4, 3, 2, 1.5)]:
            m = np.mean([play(v, *a) for v in V], 0); print(f"   {name:24s} airtime {m[0]:6.2f} ({100 * (m[0] / b[0] - 1):+.1f}%) work x{m[1] / b[1]:.2f} tries {m[2]:.1f}")
