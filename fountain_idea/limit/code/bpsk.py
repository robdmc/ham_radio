"""The codes alone: one-bit symbols in white noise at a fixed weak level, how many sent bits until read, against the limit. Decoder run from scratch at each length (steps of 2%).
Prints the mean energy per message bit over noise density (Eb/N0) at the first length read, and the limit for the rate actually reached."""
import sys, numpy as np, lowcode as lc
from scipy.optimize import brentq
esn0, trials = float(sys.argv[1]), int(sys.argv[2]); k = 1048; s2 = 1 / (2 * 10 ** (esn0 / 10)); g = np.polynomial.hermite_e.hermegauss(80)
cap = lambda s2: 1 - np.sum(g[1] * np.logaddexp(0, -(2 / s2 + 2 / np.sqrt(s2) * g[0])) / np.log(2)) / np.sqrt(2 * np.pi); C = cap(s2); print(f"Es/N0 {esn0} dB: limit {C:.4f} bit per use, {k / C:.0f} uses")
for f in (1, 2, 3): print(f"  a perfect rate-1/5 code, repeated: {5 * k * brentq(lambda r: cap(s2 / r) - .2, .01, 50):.0f} uses"); break
for v in sys.argv[3:]:
    code = lc.Code(k, 60000, v); got = []
    for i in range(trials):
        rng = np.random.default_rng(50000 + i); u = rng.integers(0, 2, k); c = code.send(u); L = 2 / s2 * (1 - 2 * c + np.sqrt(s2) * rng.normal(size=len(c))); n = k / C * .97
        while n < len(c):
            m = int(n); x = np.bincount(code.order[:m], L[:m], code.N); full, e = code.soft(x, None, 4); ok = False
            for _ in range(8):
                if ((full[:k] < 0) == u).all(): ok = True; break
                full, e = code.soft(x, e, 4)
            if ok: break
            n *= 1.02
        got.append(m)
    print(f"  {v}: mean uses {np.mean(got):.0f} +- {np.std(got) / trials ** .5:.0f}, efficiency {k / C / np.mean(got):.3f}", flush=True)
