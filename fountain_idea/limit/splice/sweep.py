"""Many cells, paired trial by trial, two processes. Same trials as bench.py. A stream that is still 8 phases when a listener finishes is the 8-phase stream, so
those trials are copied from the 8-phase run (checked equal). Usage: sweep.py SEED0 TRIALS OUT modem,modem channel:snr,snr channel:snr ...
Skips what OUT already holds. Tries start at the path's Shannon limit, as in bench.py, or with FAST=1 at 0.65 of the 8-phase airtime (tuning only)."""
import json, os, sys; sys.path[:0] = ["limit", "explore"]
from concurrent.futures import ProcessPoolExecutor
import numpy as np, bench
from splice import modems


def main():
    seed0, n, out = int(sys.argv[1]), int(sys.argv[2]), sys.argv[3]; names = sys.argv[4].split(","); cells = [(c.split(":")[0], float(s)) for c in sys.argv[5:] for s in c.split(":")[1].split(",")]
    have = {}
    if os.path.exists(out):
        for l in open(out): r = json.loads(l); have[r["modem"], r["channel"], r["snr"], r["seed"]] = r
    if seed0 == 2000:                                        # the shared baseline, give-up rule off
        for l in open("limit/bench_runs/baseline.jsonl"):
            r = json.loads(l)
            if r["modem"] == "8hs2-patient" and r["seed0"] == 2000:
                for t in r["each"]: have.setdefault(("whole", r["channel"], r["snr"], t["seed"]), t)
    f = open(out, "a"); fast = os.environ.get("FAST")
    with ProcessPoolExecutor(2) as pool:
        for c, s in cells:
            for name in ["whole"] + [m for m in names if m != "whole"]:
                jobs = []; ref = lambda k: have[("whole", c, s, k)]; start = 0 if name in ("whole", "two") or name.startswith("x") else modems.built(name).parts[1].at / 8000
                for k in range(seed0, seed0 + n):
                    if (name, c, s, k) in have: continue
                    if name != "whole" and ref(k)["read"] and ref(k)["airtime"] <= start: t = dict(ref(k), copied=True); have[name, c, s, k] = t; f.write(json.dumps(dict(t, modem=name, channel=c, snr=s)) + "\n"); continue
                    jobs.append(("splice.modems:" + name, c, s, k, .65 * ref(k)["airtime"] if fast and name != "whole" else None, 128, True))
                for j, t in zip(jobs, pool.map(bench.trial, jobs)): have[name, c, s, j[3]] = t; f.write(json.dumps(dict(t, modem=name, channel=c, snr=s)) + "\n"); f.flush()
                a = np.array([have[name, c, s, k]["airtime"] for k in range(seed0, seed0 + n)]); b = np.array([ref(k)["airtime"] for k in range(seed0, seed0 + n)]); d = a - b; read = sum(have[name, c, s, k]["read"] for k in range(seed0, seed0 + n))
                print(f"{c:9} {s:4g} dB {name:6} {a.mean():6.2f} s {1024 / a.mean():4.0f} bit/s  rate {100 * (b.mean() / a.mean() - 1):+5.1f}% (s.e. {100 * d.std(ddof=1) / n ** .5 / a.mean():.1f})  sooner/later {(d < -.005).sum()}/{(d > .005).sum()}  read {read}/{n}  run {len(jobs)}", flush=True)


if __name__ == "__main__": main()
