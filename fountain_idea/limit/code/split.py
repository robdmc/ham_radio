"""Two codes side by side, one per part of each symbol: bit `slot` of every symbol belongs to a small message part with its own turbo code, the other two bits to the rest.
With Gray labels the third bit (slot 2) is nearly unreadable alone at weak strengths (0.015 of 0.43 bit at -15 dB, perbit.py) but carries 0.13 once the other two are known,
about 30% of all the signal carries at every strength from -15 to 0 dB. So: a small code of 30% on slot 2, read after the large one. Same receiver (lowcode.Cpm)."""
import numpy as np, lowcode as lc


class Split(lc.Code):
    def __init__(self, k, n, share=.30, slot=2, variant="g11"):
        ka = int(round(k * share)); self.k, self.ka = k, ka; n = n // 3 * 3; a, b = lc.Code(ka, n // 3, variant), lc.Code(k - ka, 2 * (n // 3), variant); self.parts = a, b
        self.N = a.N + b.N; ga = np.r_[np.arange(ka), np.arange(k, k + a.N - ka)]; gb = np.r_[np.arange(ka, k), np.arange(k + a.N - ka, self.N)]; self.maps = ga, gb
        o = np.empty((n // 3, 3), np.int64); o[:, slot] = ga[a.order]; o[:, [j for j in range(3) if j != slot]] = gb[b.order].reshape(-1, 2); self.order = o.ravel()

    def coded(self, u):
        c = np.empty(self.N, np.int64)
        for p, g, v in zip(self.parts, self.maps, (u[:self.ka], u[self.ka:])): c[g] = p.coded(v)
        return c

    def soft(self, L, state, rounds):
        full = np.empty(self.N); out = []
        for i, (p, g) in enumerate(zip(self.parts, self.maps)): p.damp = self.damp; full[g], e = p.soft(L[g], None if state is None else state[i], rounds); out.append(e)
        return full, out

    def halves(self, L): h = [p.halves(L[g]) for p, g in zip(self.parts, self.maps)]; return [np.r_[x, y] for x, y in zip(*h)]
