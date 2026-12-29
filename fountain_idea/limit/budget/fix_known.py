"""fix.py look CHANNELS SNRS TRIALS   information per sent bit before the first decode, by how the path is refined (at the true-path receiver's airtime)
fix.py air CHANNELS SNRS TRIALS VARIANTS   airtime, bench trials, give-up rule off.
Path refits: built: guesses' average signal, uncertainty counted as extra noise. em: the guess's uncertainty counted in the signal's own power instead (expectation-maximisation: divide by the
average of |signal|^2, not by |average signal|^2), so a guess that agrees with the noise cannot inflate the path. own0: iterate's pfit=0 (a symbol's own soft bits left out). pre<n>: refinements before the first decode."""
import json, sys, time
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
from common import *
sys.path.insert(0, str(LIMIT / "iterate"))
import gmsk
from probe import Probe
from scipy.linalg import solveh_banded


def em_fit(y, S, w, power, R, clean_w):
    """gmsk.fit_path, weights clean_w (noise only), each copy's unknown part added to its own power."""
    n, D = S.shape; K = max(1, int(np.ceil(n / R / gmsk.KNOT))) + 3; h = n / (K - 3); ab, v, B, at = gmsk._gather(y, S, clean_w, h, K); Q = gmsk.drift(K, round(h / R, 6)); idle = np.maximum(0, 1 - abs(S) ** 2) * clean_w[:, None]
    for i in range(4):
        for j in range(i + 1):
            for d in range(D): ab[(i - j) * D, d::D][:K] += np.bincount(at + j, B[:, i] * B[:, j] * idle[:, d], K)
    for j in range(3): ab[j * D] += (Q[j][:, None] / power).ravel()
    x = solveh_banded(ab, v, lower=True, check_finite=False).reshape(K, D); return sum(B[:, i, None] * x[at + i] for i in range(4))


class Fix(Probe):
    def __init__(self, spec="built", **k):
        o = spec.split("+"); self.em = "em" in o; p = [q for q in o if q.startswith("pre")]; self.Qs = []
        super().__init__(128, 40., kind="8hs2", padding=False, thrifty=False, every=20 if "every20" in spec else 40, pfit=0. if "own0" in o else 1., pre=int(p[0][3:]) if p else 2, damp=.8 if "damp" in o else 1., **k)
    def listen(self, z, P, prior, now=None, heard=True):
        old = cpm.fit_path
        if self.em and heard and now is not None: cpm.fit_path = lambda y, S, w, power, R: em_fit(y, S, w, power, R, 1 / now[0])
        try: r = super().listen(z, P, prior, now, heard)
        finally: cpm.fit_path = old
        self.Qs.append((r[0], prior.copy())); return r


built = lru_cache(Fix)


def air(job):
    v, ch, snr, seed = job; m = built(v); body, c, e, lim, *_ = make(ch, snr, seed, m); r = m.receive(c + e, 1.25 * lim); m.Qs = []; ok = bool(r) and r[0] == body
    return dict(variant=v, channel=ch, snr=snr, seed=seed, airtime=float(r[1]) if ok else 40., read=ok)


def look(job):
    import err
    ch, snr, seed = job; out = {}; t = err.AIR.get((ch, snr, seed))
    if t is None: return None
    for v in ("built+pre6", "em+pre6"):
        m = built(v); m.Qs = []; body, c, e, *_ = make(ch, snr, seed, m); m.truth = np.eye(8)[m.symbols(body)]; n = round(t * m.rate); m.begin(m.front(c + e)[:int((.25 + t + .014) * FS) - 120], n)
        out[v] = [float(err.info(m, *q, n)) for q in m.Qs]
    return out


if __name__ == "__main__":
    what, chs, snrs, n = sys.argv[1], sys.argv[2].split(","), [float(s) for s in sys.argv[3].split(",")], int(sys.argv[4]); out = open("fix.jsonl", "a")
    with ProcessPoolExecutor(int(os.environ.get("JOBS", 1))) as pool:
        for s in snrs:
            for ch in chs:
                if what == "look":
                    T = [t for t in pool.map(look, [(ch, s, 2000 + i) for i in range(n)]) if t]
                    for v in T[0]: print(f"{ch:9} {s:4.0f} n={len(T)} {v:11} information after look 0..6: " + " ".join(f"{x:.3f}" for x in np.mean([t[v] for t in T], 0)), flush=True)
                else:
                    for v in sys.argv[5].split(","):
                        T = list(pool.map(air, [(v, ch, s, 2000 + i) for i in range(n)])); [out.write(json.dumps(t) + "\n") for t in T]; out.flush(); a = np.array([t["airtime"] for t in T])
                        print(f"{ch:9} {s:4.0f} {v:14} read {sum(t['read'] for t in T)}/{n} airtime {a.mean():6.2f} +-{a.std() / n ** .5:.2f} median {np.median(a):.2f} -> {1024 / a.mean():4.0f} bit/s", flush=True)
