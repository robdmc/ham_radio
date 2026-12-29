"""first.py CHANNELS SNRS TRIALS: true information per sent bit at the first look, by what the search is given (true-path receiver's airtime, tuning from the noiseless signal)."""
from fix import *
import err
NAMES = ("built", "built, true noise", "known symbols, right weights", "4 x known symbols", "true symbols, delayed copy of the noise", "true path, built's weights", "true path")


def one(job):
    ch, snr, seed = job; t = err.AIR.get((ch, snr, seed))
    if t is None: return None
    m = err.ms.setdefault("w", err.Watch(tuned=True)); body, c, e, *_ = make(ch, snr, seed, m); m.tell(body, c, FS / 3000 / 10 ** (snr / 10)); m.shots, m.Qs = [], []; n = round(t * m.rate); y = m.front(c + e)[:int((.25 + t + .014) * FS) - 120]; m.begin(y, n)
    z = m.cut(y, n, m.tun); N = len(z); H0, nv = m.H0, m.var; k = m.known[:n]; prior = np.where(k[:, None], m.truth[:n], 1 / 8); H1 = m.shots[0][2]["H"]; w1 = 1 / m.shots[0][1]; W = np.full(N, 1 / nv); power = np.maximum(np.mean(abs(H0) ** 2, 0), 1e-3 * np.sum(abs(H0) ** 2) / N); st = np.sum(abs(H0) ** 2, 1)
    def known(k):
        S = copies(np.where(k[:, None], m.truth[:n], 1 / 8), m, N); return fit_path(z, S, 1 / (nv + st * np.maximum(0, 1 - abs(S[:, 2]) ** 2)), power, m.R)
    rng = np.random.default_rng(seed); more = k.copy(); more[rng.permutation(np.flatnonzero(~k))[:3 * k.sum()]] = True
    # fit error of the true-symbol fit, but from noise that the search does not see
    other = rng.normal(size=(len(c), 2)) @ [1, 1j] * np.std(e) / np.sqrt(2); zz = m.cut(m.front(c + other)[:len(y)], n, m.tun)[:N]; H4 = fit_path(zz, m.S0, W, power, m.R); out = []; sig = np.mean(abs(m.z0[:N]) ** 2)
    for H, w in ((H1, w1), (H1, W), (known(k), W), (known(more), W), (H4, W), (H0, w1), (H0, W)):
        Q = search(z, H.copy(), w, table(m.kind), prior, *maps(8, 2), m.spr, TAPS[0]); out.append((float(err.info(m, Q, prior, n)), float(np.mean(abs(np.sum((H - H0) * m.S0, 1)) ** 2) / sig)))
    return out


if __name__ == "__main__":
    n = int(sys.argv[3]); print("information per sent bit (path error over signal): " + " | ".join(NAMES))
    for s in map(float, sys.argv[2].split(",")):
        for ch in sys.argv[1].split(","): T = np.array([t for t in (one((ch, s, 2000 + i)) for i in range(n)) if t]); print(f"{ch:9} {s:4.0f} n={len(T)} " + " | ".join(f"{a:.3f} ({b:.3f})" for a, b in T.mean(0)), flush=True)
