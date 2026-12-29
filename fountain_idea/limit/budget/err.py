"""err.py CHANNELS SNRS TRIALS: how wrong the receiver's path is, in the signal's own terms, at the airtime where the true-path receiver reads (from run.jsonl).
Error = |sum over copies of (fitted - true) x true signal|^2. As a multiple of the noise in the same samples ("rise": 1 = the noise is doubled).
Looks: first (known symbols only), start (after the two refinements), last (last pass made). The fit is linear once its weights are set, so with the true
symbols it splits exactly into lag (fit of the noiseless signal minus the path) and noise let in (fit of the noise alone).
Also the information the soft bits truly carry per sent bit at the first decode and the last, against the same with the path known, and the noise estimate over the truth."""
import json, sys
from concurrent.futures import ProcessPoolExecutor
from common import *
AIR = {(t["channel"], t["snr"], t["seed"]): t["airtime"] for t in map(json.loads, open("run.jsonl")) if t["variant"] == "known" and t["read"]}


class Watch(Oracle):
    def listen(self, z, P, prior, now=None, heard=True):
        keep = {}; import cpm as C; real = C.fit_path
        def tap(y, S, w, power, R): H = real(y, S, w, power, R); keep.update(H=H, w=w, power=power, S=S); return H
        C.fit_path = tap
        try: r = super().listen(z, P, prior, now, heard)
        finally: C.fit_path = real
        if self.stage != "known":
            H0 = self.path0(z) if self.H0 is None or len(self.H0) == len(z) else self.H0; e = np.sum((keep["H"] - H0) * self.S0, 1); self.shots.append((abs(e) ** 2, r[1][0], keep))
        self.Qs.append((r[0], prior.copy())); return r


def info(m, Q, prior, n):
    """True information per sent bit in the soft bits as handed to the decoder (own belief left out), best single scaling."""
    kn = m.known[:n]; v = np.argmax(m.truth[:n], 1)[~kn]; own = m.bits(prior[~kn], np.ones((int((~kn).sum()), 8))); x = np.clip(m.bits(Q[~kn], prior[~kn]) - own, -40, 40) * (1 - 2 * m.bit[v])
    return max(1 - np.mean(np.logaddexp(0, -a * x)) / np.log(2) for a in np.arange(.1, 1.31, .1))


ms = {}


def one(job):
    ch, snr, seed = job; m = ms.setdefault("b", Watch(tuned=True)); g = ms.setdefault("k", Watch(first="known", later="known", tuned=True)); body, c, e, lim, *_ = make(ch, snr, seed, m); t = AIR.get((ch, snr, seed))
    if t is None: return None
    var = FS / 3000 / 10 ** (snr / 10); y = m.front(c + e); n = round(t * m.rate); end = int((.25 + t + .014) * FS) - 120
    for q in (m, g): q.tell(body, c, var); q.shots, q.Qs = [], []; q.got = bool(q.attempt(y[:end], n))
    N = len(m.H0); power = np.sum(abs(m.H0) ** 2, 1); s2 = smooth(abs(m.z0[:N]) ** 2, 60); nv = m.var; out = dict(channel=ch, snr=snr, seed=seed, air=t, read=m.got, passes=len(m.Qs) - 2)
    for name, i in (("first", 0), ("start", 2), ("last", -1)):
        er, est, _ = m.shots[i]; out[name] = float(er.mean() / nv); out[name + "_strong"] = float(er[s2 >= np.median(s2)].mean() / nv); out[name + "_weak"] = float(er[s2 < np.median(s2)].mean() / nv); out[name + "_noise"] = float(np.exp(np.mean(np.log(est / nv))))
    # split with the true symbols, weights as at the end of the loop with the truth (noise level only)
    w = np.full(N, 1 / nv); pw = np.maximum(np.mean(abs(m.H0) ** 2, 0), 1e-3 * power.mean()); z = m.cut(y[:end], n, m.tun)[:N]; f = lambda q, S: np.sum(fit_path(q, S, w, pw, m.R) * m.S0, 1)
    out["true_lag"] = float(np.mean(abs(f(m.z0[:N], m.S0) - np.sum(m.H0 * m.S0, 1)) ** 2) / nv); out["true_noise"] = float(np.mean(abs(f(z - m.z0[:N], m.S0)) ** 2) / nv)
    # the first look: known symbols only. their own signal, everybody else's signal, noise
    k = m.known[:n]; Pk = np.where(k[:, None], m.truth[:n], 1 / 8); Sk = copies(Pk, m, N); wk = m.shots[2][2]["w"] * 0 + 1 / (nv + power * np.maximum(0, 1 - abs(Sk[:, 2]) ** 2)); f2 = lambda q: np.sum(fit_path(q, Sk, wk, pw, m.R) * m.S0, 1); mine = np.sum(m.H0 * Sk, 1)
    out["known_lag"] = float(np.mean(abs(f2(mine) - np.sum(m.H0 * m.S0, 1)) ** 2) / nv); out["known_others"] = float(np.mean(abs(f2(m.z0[:N] - mine)) ** 2) / nv); out["known_noise"] = float(np.mean(abs(f2(z - m.z0[:N])) ** 2) / nv)
    out["signal"] = float(np.mean(abs(m.z0) ** 2) / nv)
    for name, q in (("built", m), ("known", g)): out["info0_" + name] = float(info(q, *q.Qs[2], n)); out["info9_" + name] = float(info(q, *q.Qs[-1], n))
    return out


if __name__ == "__main__":
    n = int(sys.argv[3]); out = open("err.jsonl", "a"); keys = ("signal", "first", "start", "last", "last_strong", "last_weak", "start_noise", "last_noise", "true_lag", "true_noise", "known_lag", "known_others", "known_noise", "info0_built", "info0_known", "info9_built", "info9_known")
    print("channel snr trials(read) " + " ".join(keys))
    with ProcessPoolExecutor(1) as pool:
        for s in map(float, sys.argv[2].split(",")):
            for ch in sys.argv[1].split(","):
                T = [t for t in pool.map(one, [(ch, s, 2000 + i) for i in range(n)]) if t]; [out.write(json.dumps(t) + "\n") for t in T]; out.flush()
                print(f"{ch:9} {s:4.0f} {len(T)}({sum(t['read'] for t in T)}) " + " ".join(f"{k}={np.mean([t[k] for t in T]):.3f}" for k in keys), flush=True)
