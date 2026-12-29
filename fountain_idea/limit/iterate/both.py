"""`iterate.fixed:best`: on a weak try, the loop as built runs first and the weak-signal loop second, so a try reads whenever either loop reads.
Every try the patient receiver reads, this one reads too (the first run IS the patient receiver's), so its airtime is never longer, signal by signal;
and every try the weak-signal loop alone (`auto25`) reads, this one reads. Strong tries (first soft bits claim `auto` bit each or more) run as built, once.
What differs from explore/cpm.py is set out in CHANGES.md.
"""
import os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import probe
from cpm import crc24, known_bits, loud


class Both(probe.Probe):
    def attempt(self, y, n, loops=10, begun=None):
        begun = begun or self.begin(y, n); heard = self.heard; r = self.loop(begun, n, False)
        if r is not None or not self.weak: return r
        self.heard = heard; return self.loop(begun, n, True)

    def loop(self, begun, n, weak):
        """One run of the pass loop from the state `begin` left. weak=False: explore/cpm.py attempt (padding off, no give-up rule). weak=True: the weak-signal loop."""
        code = self.code; raw, P, prior, Q, state, _ = begun; P, prior = P.copy(), prior.copy(); known = self.known[:n]; d = int((~known).sum()); slot = code.order[:d * self.b].reshape(d, self.b); sign = 1 - 2 * self.flip[:d]; k = code.k; ext, before = np.zeros(k), np.zeros(slot.shape)
        count = lambda x: np.bincount(slot.ravel(), x.ravel(), 5 * k); scale = 1.; pfit, damp, loops = (0., self.damp, self.loops) if weak else (1., 1., 10); z = lambda: raw - loud(raw - self.heard, self.R) if self.notch else raw
        def soft(scale):
            x = np.clip(self.bits(Q[~known], prior[~known]) * sign - before, -40, 40)
            if self.honest:
                for _ in range(2): scale = float(np.clip(scale * max(self.honesty(count(x * scale)), .05) ** self.honest, .3, 1))
                x = x * scale
            return x, scale
        for loop in range(loops):
            if loop: Q, state = self.listen(z(), P, prior, state)
            x, scale = soft(scale)
            if loop == 0:
                self.weak = known_bits(x) / x.size < self.auto      # the switch: what the first soft bits claim, bit per sent bit
                if weak and self.more:
                    for _ in range(self.more): g = Q ** .5 * prior; Q, state = self.listen(z(), g / g.sum(1, keepdims=True), prior, state)      # refine the path further before the first decode
                    x, scale = soft(scale)
            c = count(x); full, ext = code.soft(c, ext, self.rounds); b = np.packbits(full[:k] < 0).tobytes()
            if int.from_bytes(b[-3:], "big") == crc24(b[:-3]): self.last = (loop + 1, scale); return b[:-3]
            now = np.clip(full[slot], -30, 30); before = np.clip(now - x, -30, 30) * damp; prior[~known] = self.phases(before * sign); P[~known] = self.phases((before + pfit * x) * sign)
        return None


def best(size): return Both(size, 40., kind="8hs2", padding=False, thrifty=False, auto=.25, damp=.8, loops=20, more=4)
