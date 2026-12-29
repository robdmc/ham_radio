"""The 2-phase signal multiplied by itself: mean of s[m] * s[m + lag] over random symbols, by position within the symbol (the signal squared carries no data).
In the part's own untwisted frame, at the receiver's samples."""
import sys, numpy as np
sys.path.insert(0, "/Users/rob/rob/repos/ham_radio/fountain_idea/limit/iterate"); sys.path.insert(0, "/Users/rob/rob/repos/ham_radio/fountain_idea/explore")
from fsnap import stream
def rho(kind, lags=4, n=40000, seed=1):
    M, sps, dec, _, L = stream.KINDS[kind]; spr = sps // dec; v = np.random.default_rng(seed).integers(0, M, n); s = stream.believed(np.eye(M)[v], stream.table(kind), L, spr)[L * spr:]; m = np.arange(lags, len(s) - lags)
    return np.array([[np.mean((s[m] * s[m + d])[(m % spr) == j]) for d in range(-lags, lags + 1)] for j in range(spr)]), np.mean(abs(s) ** 2)
if __name__ == "__main__":
    for kind in sys.argv[1:]:
        r, p = rho(kind); print(kind, "mean |s|^2", round(float(p), 3)); np.set_printoptions(precision=3, suppress=True, linewidth=200); print(abs(r)); print(np.angle(r))
