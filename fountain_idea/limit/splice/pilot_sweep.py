"""Paired cells for pilots.py, two processes, the same trials as bench.py. pilot_sweep.py SEED0 OUT name,name channel:snr:trials ...
FAST=1 (tuning only): tries start at 0.7 of the airtime `today` needed. Results already in OUT are not run again."""
import json, os, sys; sys.path[:0] = ["limit", "explore"]
from concurrent.futures import ProcessPoolExecutor
import numpy as np, bench


def main():
    seed0, out, names = int(sys.argv[1]), sys.argv[2], sys.argv[3].split(","); have = {}; fast = os.environ.get("FAST")
    if os.path.exists(out):
        for l in open(out): r = json.loads(l); have[r["modem"], r["channel"], r["snr"], r["seed"]] = r
    f = open(out, "a")
    with ProcessPoolExecutor(2) as pool:
        for name in ["today"] + [n for n in names if n != "today"]:
            for cell in sys.argv[4:]:
                c, s, n = cell.split(":"); s, n = float(s), int(n); S = range(seed0, seed0 + n); jobs = [("splice.pilots:" + name, c, s, k, .7 * have["today", c, s, k]["airtime"] if fast and name != "today" else None, 128, True) for k in S if (name, c, s, k) not in have]
                for j, t in zip(jobs, pool.map(bench.trial, jobs)): r = dict(t, modem=name, channel=c, snr=s); have[name, c, s, j[3]] = r; f.write(json.dumps(r) + "\n"); f.flush()
                a, b = (np.array([have[m, c, s, k]["airtime"] for k in S]) for m in (name, "today")); d = a - b
                print(f"{name:20} {c:9} {s:4g} dB {a.mean():6.2f} s {1024 / a.mean():4.0f} bit/s  rate {100 * (b.mean() / a.mean() - 1):+5.1f}% (s.e. {100 * d.std(ddof=1) / n ** .5 / a.mean():.1f})  {(d < -.005).sum()}/{(d > .005).sum()}  read {sum(have[name, c, s, k]['read'] for k in S)}/{n}", flush=True)


if __name__ == "__main__": main()
