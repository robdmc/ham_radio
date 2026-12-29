"""extras.py CHANNELS SNRS TRIALS VARIANTS: what separates the known-path receiver from the ideal code. Variants of `known`:
sharp<x>: search weights x x (the front end keeps 3 samples a symbol of noise filtered to +-285 Hz, so they come out about 1.4 too sharp);
fine: tries every 1% of airtime, not 5%; long: 512 bytes; loops1: one pass; loops30: thirty passes. Several joined by +."""
import run, json, sys, time
from common import *
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache


class Known(Oracle):
    def __init__(self, spec):
        super().__init__(first="known", later="known", tuned=True); o = spec.split("+"); self.size = 512 if "long" in o else 128; self.scale = 1.; self.nl = 10
        if self.size != 128: cpm.Cpm.__init__(self, self.size, 60., kind="8hs2", padding=False, thrifty=False)
        for q in o:
            if q.startswith("sharp"): self.scale = float(q[5:])
            if q.startswith("loops"): self.nl = int(q[5:])
            if q == "fine": self.tries = lambda: (round(t * self.rate) / self.rate for t in self.first * 1.01 ** np.arange(500) if t < self.seconds)
    def attempt(self, y, n): return super().attempt(y, n, self.nl)
    def path0(self, z):
        fresh = self.H0 is None; H = super().path0(z)
        if fresh and self.scale != 1.: self.miss = (self.miss + self.var) / self.scale - self.var
        return H


built = lru_cache(Known)


def one(job):
    v, ch, snr, seed = job; m = built(v); t0 = time.time(); msg, path, noise = (np.random.default_rng([seed, k]) for k in range(3)); body = msg.bytes(m.size); x = m.send(body); d, H = bench.draw(ch, path); c = np.r_[np.zeros(LEAD), bench.through(x, d, H), np.zeros(TAIL)]
    e = noise.normal(size=(len(c), 2)) @ [1, 1j] * np.sqrt(FS / 3000 / 10 ** (snr / 10) / 2); lim = bench.limit_airtime(d, H, snr, 8 * m.size); m.tell(body, c, FS / 3000 / 10 ** (snr / 10)); r = m.receive(c + e, (1.4 if "fine" in v else 1.25) * lim); ok = bool(r) and r[0] == body
    return dict(variant="known:" + v, channel=ch, snr=snr, seed=seed, airtime=float(r[1]) if ok else m.seconds, read=ok, limit=lim, work=time.time() - t0)


if __name__ == "__main__":
    n = int(sys.argv[3]); out = open("extras.jsonl", "a")
    with ProcessPoolExecutor(1) as pool:
        for s in map(float, sys.argv[2].split(",")):
            for ch in sys.argv[1].split(","):
                for v in sys.argv[4].split(","):
                    T = list(pool.map(one, [(v, ch, s, 2000 + i) for i in range(n)])); [out.write(json.dumps(t) + "\n") for t in T]; out.flush(); a = np.array([t["airtime"] for t in T])
                    print(f"{ch:9} {s:4.0f} {v:14} read {sum(t['read'] for t in T)}/{n} airtime {a.mean():6.2f} +-{a.std() / n ** .5:.2f} -> {(4096 if 'long' in v else 1024) / a.mean():4.0f} bit/s; {np.mean([t['work'] for t in T]):.1f} s work", flush=True)
