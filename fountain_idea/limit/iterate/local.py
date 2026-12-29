"""Candidate beyond `iterate.fixed:best` (tuning-seed evidence only, see TRIALS.md): the weak / strong choice made stretch by stretch instead of once per try.
On a fading path one try holds strong and weak stretches. Here, at the end of every pass, each data symbol is called strong or weak by what the soft bits
around it claim (mean over +-win data symbols); a strong symbol's belief for the path refit keeps its own soft bits (as built), a weak one's does not and
its feedback is scaled by `damp` (the weak-signal loop of `best`). Passes allowed and extra refinements still follow the whole try's claim, as in `best`.
bench: --modem iterate.local:best2
"""
import os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import probe
from cpm import crc24, known_bits, loud, smooth


class Local(probe.Probe):
    def __init__(self, *a, win=20, edge=.25, long=.25, **k): super().__init__(*a, **k); self.win, self.edge, self.long = win, edge, long      # edge: a stretch is weak under this claim; long: the try gets 20 passes and extra refinements under this claim

    def attempt(self, y, n, loops=10, begun=None):
        code = self.code; raw, P, prior, Q, state, self.heard = begun or self.begin(y, n); P, prior = P.copy(), prior.copy(); known = self.known[:n]; d = int((~known).sum()); slot = code.order[:d * self.b].reshape(d, self.b); sign = 1 - 2 * self.flip[:d]; k = code.k; ext, before = np.zeros(k), np.zeros(slot.shape)
        count = lambda x: np.bincount(slot.ravel(), x.ravel(), 5 * k); scale = 1.; loops = 10; loop = 0; z = lambda: raw - loud(raw - self.heard, self.R) if self.notch else raw
        def soft(scale):
            x = np.clip(self.bits(Q[~known], prior[~known]) * sign - before, -40, 40)
            if self.honest:
                for _ in range(2): scale = float(np.clip(scale * max(self.honesty(count(x * scale)), .05) ** self.honest, .3, 1))
                x = x * scale
            return x, scale
        while loop < loops:
            if loop: Q, state = self.listen(z(), P, prior, state)
            x, scale = soft(scale)
            if loop == 0 and known_bits(x) / x.size < self.long:
                loops = self.loops
                for _ in range(self.more): g = Q ** .5 * prior; Q, state = self.listen(z(), g / g.sum(1, keepdims=True), prior, state)
                if self.more: x, scale = soft(scale)
            c = count(x); full, ext = code.soft(c, ext, self.rounds); b = np.packbits(full[:k] < 0).tobytes()
            if int.from_bytes(b[-3:], "big") == crc24(b[:-3]): self.last = (loop + 1, scale); return b[:-3]
            p = 1 / (1 + np.exp(np.minimum(abs(x), 40))); claim = smooth((1 + p * np.log2(p) + (1 - p) * np.log2(1 - p)).mean(1), self.win); strong = (claim >= self.edge)[:, None]      # what the soft bits around each data symbol claim
            now = np.clip(full[slot], -30, 30); before = np.clip(now - x, -30, 30) * np.where(strong, 1., self.damp); prior[~known] = self.phases(before * sign); P[~known] = self.phases((before + strong * x) * sign); loop += 1
        return None


def make(size, **k): return Local(size, 40., kind="8hs2", padding=False, thrifty=False, damp=.8, loops=20, more=4, **k)


def best2(size): return make(size)


def best2w40(size): return make(size, win=40)


def best2e30(size): return make(size, edge=.30)
