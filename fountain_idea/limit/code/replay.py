"""Replays give-up rules on recorded traces: python replay.py FILE... Airtime, work (listens x seconds of signal, 3 for the first look) and tries lost, per rule."""
import json, sys, itertools, collections, numpy as np, rules


def load(files):
    s = collections.defaultdict(list)
    for f in files:
        for l in open(f): r = json.loads(l); s[r["variant"], r["snr"], r["seed"]].append(r)
    return s


def play(tries, rule, loops, every=1, skip=0):
    """-> airtime, listens x seconds"""
    work = 0
    for r in tries[skip::every]:
        h = r["trace"][:loops]; stop = next((i + 1 for i in range(len(h)) if not (r["ok"] and i == len(r["trace"]) - 1) and rule(h[:i + 1])), None)
        work += (2 + (stop or len(h))) * r["t"]
        if r["ok"] and stop is None and len(h) == len(r["trace"]): return r["t"], work
    return tries[-1]["t"] * 1.05, work                       # not read in the window: counted as one more step (a floor)


if __name__ == "__main__":
    s = load(sys.argv[1:]); groups = sorted({k[:2] for k in s})
    R = {"old": rules.old, "off": rules.third, "never": lambda h: False}
    for f, n, g, l in itertools.product((0, .6, .7), (0, .8, .9), (.005, .01, .02), (2, 3)): R[f"first {f} need {n} gain {g}/{l}"] = rules.make(f, n, g, l)
    for grp in groups:
        T = [v for k, v in sorted(s.items()) if k[:2] == grp and any(r["ok"] for r in v[:-3])]; print(grp, len(T), "signals"); base = None; rows = []
        for loops in (10, 16):
            for every in (1, 2):
                for name, r in R.items():
                    a = np.array([np.mean([play(t, r, loops, every, sk) for sk in range(every)], 0) for t in T]); rows.append((name, loops, every, a))
                    if (name, loops, every) == ("off", 10, 2): base = a
        for name, loops, every, a in rows:
            if name in ("old", "off", "never") or (every == 2 and a[:, 0].mean() < base[:, 0].mean() * 1.01 and a[:, 1].mean() < .7 * base[:, 1].mean()):
                d = a[:, 0] - base[:, 0]; print(f"  {name:32s} passes {loops} step {2.5 * every}%: airtime {a[:, 0].mean():6.2f} ({d.mean():+.2f}, worse {np.sum(d > 1e-6)} better {np.sum(d < -1e-6)}), work {a[:, 1].mean() / base[:, 1].mean():.2f}")
