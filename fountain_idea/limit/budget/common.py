"""Shared pieces of the fading loss budget: the bench's own trials with the clean signal kept, and a receiver that can be handed truths."""
import os, sys
from pathlib import Path
LIMIT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(LIMIT))
import bench, numpy as np
import cpm
from cpm import table, believed, moved, fit_path, smooth, search, maps, TAPS, NEAR, loud

FS, LEAD, TAIL = bench.FS, bench.LEAD, bench.TAIL


def make(channel, snr, seed, m):
    """Exactly bench.trial's message, path and noise. -> body, clean, noise, limit airtime, d, H"""
    msg, path, noise = (np.random.default_rng([seed, k]) for k in range(3)); body = msg.bytes(128); x = np.asarray(m.send(body)); x = x / np.max(abs(x)); d, H = bench.draw(channel, path)
    c = np.r_[np.zeros(LEAD), bench.through(x, d, H), np.zeros(TAIL)]; e = noise.normal(size=(len(c), 2)) @ [1, 1j] * np.sqrt(FS / 3000 / 10 ** (snr / 10) / 2)
    return body, c, e, bench.limit_airtime(d, H, snr, 1024), d, H


def copies(P, m, N):
    s = believed(P, table(m.kind), m.L, m.spr); s = np.r_[s, np.zeros(N + 8)][:N + 8]; return np.array([moved(s, v)[:N] for v in TAPS]).T


def best_path(z0, S, R):
    """The five-copy path that explains the noiseless signal."""
    t = np.mean(abs(z0) ** 2); H = fit_path(z0, S, np.full(len(z0), 1e4 / t), np.full(S.shape[1], t), R); return H


class Oracle(cpm.Cpm):
    """mode: which looks get which truth. first / later, each one of
         built   as in explore/cpm.py
         genie   path, noise fitted from the true symbols, noisy signal
         known   the path itself (five copies fitted to the noiseless signal) and the true noise level
       tuned: tuning and timing found on the noiseless signal."""
    def __init__(self, first="built", later="built", tuned=False, **k): super().__init__(128, 40., kind="8hs2", padding=False, thrifty=False, **k); self.first_look, self.later, self.tuned = first, later, tuned

    def tell(self, body, clean, noise_var):
        self.truth = np.eye(self.M)[self.symbols(body)]; self.clean = self.front(clean); self.var = noise_var * np.sum(self.fir ** 2); self.looks = 0; self.log = []

    def tune(self, y, n): self.n = n; self.tun = super().tune(self.clean[:len(y)] if self.tuned else y, n); return self.tun

    def begin(self, y, n):
        self.stage = self.first_look; self.H0 = None; self.y_len = len(y); r = super().begin(y, n); self.stage = self.later; return r

    def path0(self, z):
        if self.H0 is None:
            z0 = self.cut(self.clean[:self.y_len], self.n, self.tun)[:len(z)]; self.S0 = copies(self.truth[:self.n], self, len(z)); self.H0 = best_path(z0, self.S0, self.R); self.z0 = z0; self.miss = abs(z0 - np.sum(self.H0 * self.S0, 1)) ** 2
        return self.H0

    def listen(self, z, P, prior, now=None, heard=True):
        if self.stage == "genie": return super().listen(z, self.truth[:len(P)], prior, now, True)
        if self.stage != "known": return super().listen(z, P, prior, now, heard)
        H = self.path0(z); w = 1 / (self.var + smooth(self.miss, 16)); Q = search(z, H[:, NEAR].copy(), w, table(self.kind), prior, *maps(self.M, self.L), self.spr, TAPS[NEAR][0]); self.heard = np.sum(H * self.S0, 1)
        st = np.sum(abs(H) ** 2, 1); return Q, (1 / w, st, np.maximum(np.mean(abs(H) ** 2, 0), 1e-3 * st.mean()))


VARIANTS = {"patient": {}, "tuned": dict(tuned=True), "genie": dict(first="genie", later="genie"), "genie_tuned": dict(first="genie", later="genie", tuned=True), "known": dict(first="known", later="known", tuned=True),
            "start": dict(first="known", later="built", tuned=True), "finish": dict(first="built", later="known", tuned=True), "finish_genie": dict(first="built", later="genie")}
