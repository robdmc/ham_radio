"""fix2.py look|air CHANNELS SNRS TRIALS VARIANTS (joined by +): the first path fit repeated on known symbols only, with weights learned from the fit before.
kno<n>: n repeats. mle: the power per copy and the noise level from a likelihood search over (total signal power, share of copies) are not guessed but fitted: each copy's power is
the average of |fit|^2 plus the fit's own uncertainty (expectation-maximisation on known symbols), noise = total - signal. pre<n>, own0, em, damp: as fix.py."""
import fix
from fix import *


class Fix2(Fix):
    def __init__(self, spec):
        super().__init__(spec); self.pfit = .5 if "half" in spec else self.pfit; q = [int(o[3:]) for o in spec.split("+") if o.startswith("kno")]; self.kno = q[0] if q else 0; self.mle = "mle" in spec
    def begin(self, y, n):
        self.left = self.kno; return super().begin(y, n)
    def listen(self, z, P, prior, now=None, heard=True):
        r = super().listen(z, P, prior, now, heard)
        while now is None and self.left:
            self.left -= 1; self.Qs.pop(); state = self.learn(z, P, r[1]) if self.mle else r[1]; r = super().listen(z, P, prior, state, False)
        return r
    def learn(self, z, P, state):
        """Power per copy and noise level from the known symbols, 12 rounds."""
        N = len(z); S = copies(P, self, N); total = np.mean(abs(z) ** 2); D = S.shape[1]; pw = np.full(D, total / D / 4); var = np.maximum(0, 1 - abs(S[:, 2]) ** 2); known = var < .5; width = self.reach
        for _ in range(12):
            nv = max(total - pw.sum(), .05 * total); w = 1 / (nv + pw.sum() * var); H = fit_path(z, S, w, pw, self.R)
            seen = np.array([smooth(abs(S[:, d]) ** 2 * w, width) * (2 * width + 1) for d in range(D)]).T; pw = np.maximum(np.mean(abs(H) ** 2 + 1 / (1 / pw + seen), 0), 1e-4 * total)
            pw *= min(1, .95 * total / pw.sum())
        return np.full(N, nv), np.full(N, pw.sum()), pw


fix.built = lru_cache(Fix2)
def look(job):
    import err
    ch, snr, seed, vs = job; out = {}; t = err.AIR.get((ch, snr, seed))
    if t is None: return None
    for v in vs:
        m = fix.built(v); m.Qs = []; body, c, e, *_ = make(ch, snr, seed, m); m.truth = np.eye(8)[m.symbols(body)]; n = round(t * m.rate); m.begin(m.front(c + e)[:int((.25 + t + .014) * FS) - 120], n); out[v] = [float(err.info(m, *q, n)) for q in m.Qs]
    return out
def air(job): return fix.air(job)


if __name__ == "__main__":
    what, chs, snrs, n, vs = sys.argv[1], sys.argv[2].split(","), [float(s) for s in sys.argv[3].split(",")], int(sys.argv[4]), sys.argv[5].split(","); out = open("fix.jsonl", "a")
    with ProcessPoolExecutor(int(os.environ.get("JOBS", 1))) as pool:
        for s in snrs:
            for ch in chs:
                if what == "look":
                    T = [t for t in pool.map(look, [(ch, s, 2000 + i, vs) for i in range(n)]) if t]
                    for v in vs: print(f"{ch:9} {s:4.0f} n={len(T)} {v:18} information at the first look and after each refinement: " + " ".join(f"{x:.3f}" for x in np.mean([t[v] for t in T], 0)), flush=True)
                else:
                    for v in vs:
                        T = list(pool.map(air, [(v, ch, s, 2000 + i) for i in range(n)])); [out.write(json.dumps(t) + "\n") for t in T]; out.flush(); a = np.array([t["airtime"] for t in T])
                        print(f"{ch:9} {s:4.0f} {v:18} read {sum(t['read'] for t in T)}/{n} airtime {a.mean():6.2f} +-{a.std() / n ** .5:.2f} median {np.median(a):.2f} -> {1024 / a.mean():4.0f} bit/s", flush=True)
