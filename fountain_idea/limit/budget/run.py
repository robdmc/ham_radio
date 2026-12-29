"""run.py CHANNELS SNRS TRIALS VARIANTS [OUT]: the receiver handed various truths, on the bench's trials (seed0 2000)."""
import json, sys, time
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
from common import *


@lru_cache
def built(v): return Oracle(**VARIANTS[v])


def one(job):
    v, ch, snr, seed = job; m = built(v); t0 = time.time(); body, c, e, lim, *_ = make(ch, snr, seed, m); m.tell(body, c, FS / 3000 / 10 ** (snr / 10)); r = m.receive(c + e, 1.25 * lim); ok = bool(r) and r[0] == body
    return dict(variant=v, channel=ch, snr=snr, seed=seed, airtime=float(r[1]) if ok else 40., read=ok, limit=lim, work=time.time() - t0)


if __name__ == "__main__":
    chs, snrs, n, vs = sys.argv[1].split(","), [float(s) for s in sys.argv[2].split(",")], int(sys.argv[3]), sys.argv[4].split(","); out = open(sys.argv[5] if len(sys.argv) > 5 else "run.jsonl", "a")
    with ProcessPoolExecutor(int(os.environ.get("JOBS", 1))) as pool:
        for s in snrs:
            for ch in chs:
                for v in vs:
                    T = list(pool.map(one, [(v, ch, s, 2000 + i) for i in range(n)])); [out.write(json.dumps(t) + "\n") for t in T]; out.flush(); a = np.array([t["airtime"] for t in T])
                    print(f"{ch:9} {s:4.0f} {v:12} read {sum(t['read'] for t in T)}/{n} airtime {a.mean():6.2f} +-{a.std() / n ** .5:.2f} median {np.median(a):6.2f} -> {1024 / a.mean():4.0f} bit/s; {np.mean([t['work'] for t in T]):.1f} s work", flush=True)
