"""The receiver as built against variants of itself, same signals and noise (white noise, steady channel, 128 bytes, padding off):
  thrifty / honest      the give-up rule and the scaling of soft bits, as in explore/cpm.py
  genie                 the path fit, the noise estimate and the echo removal are given the TRUE symbols (the search and decoder are not):
                        what the loop would do if the channel were known from the start, as it is on the model
  loops, rounds         passes of (listen, decode) per try and turbo rounds per pass (as built: 10 and 3)
usage: probe.py SNR SINCE TRIALS variant [variant ...]     variant = name:key=value,key=value   e.g.  built  free:thrifty=0  genie:thrifty=0,genie=1
"""
import sys, time, numpy as np
sys.path.insert(0, "/Users/rob/rob/repos/ham_radio/fountain_idea/explore")
import cpm, pad
from cpm import crc24, known_bits, loud


class Probe(cpm.Cpm):
    def __init__(self, *a, genie=False, loops=10, rounds=3, damp=1., **k): super().__init__(*a, **k); self.genie, self.loops, self.rounds, self.damp, self.truth = genie, loops, rounds, damp, None

    def listen(self, z, P, prior, now=None, heard=True):
        if self.genie: P, heard = self.truth[:len(P)], True
        return super().listen(z, P, prior, now, heard)

    def attempt(self, y, n, loops=10, begun=None):
        """explore/cpm.py attempt with padding off, plus loops / rounds / damp as settings."""
        code = self.code; raw, P, prior, Q, state, self.heard = begun or self.begin(y, n); P, prior = P.copy(), prior.copy(); known = self.known[:n]; d = int((~known).sum()); slot = code.order[:d * self.b].reshape(d, self.b); sign = 1 - 2 * self.flip[:d]; k = code.k; ext, before = np.zeros(k), np.zeros(slot.shape)
        count = lambda x: np.bincount(slot.ravel(), x.ravel(), 5 * k); scale, hx, hf = 1., [], []
        for loop in range(self.loops):
            if loop: Q, state = self.listen(raw - loud(raw - self.heard, self.R) if self.notch else raw, P, prior, state)
            x = np.clip(self.bits(Q[~known], prior[~known]) * sign - before, -40, 40)
            if self.honest:
                for _ in range(2): scale = float(np.clip(scale * max(self.honesty(count(x * scale)), .05) ** self.honest, .3, 1))
                x = x * scale
            if self.thrifty and loop == 2 and known_bits(x) < .8 * k: return None
            c = count(x); full, ext = code.soft(c, ext, self.rounds); b = np.packbits(full[:k] < 0).tobytes()
            if int.from_bytes(b[-3:], "big") == crc24(b[:-3]): self.last = (loop + 1, scale); return b[:-3]
            hx.append(known_bits(x) / k); hf.append(known_bits(full[:k]) / k)
            if loop == 0: enough = hx[0] * k >= .75 * k and scale >= .35
            if self.thrifty and not (enough and (loop < 2 or hf[-1] >= .85 or hf[-1] - min(hf[-3:]) >= .05 and hf[-1] >= max(hf) or hx[-1] - hx[-3] >= .05)): return None
            now = np.clip(full[slot], -30, 30); before = np.clip(now - x, -30, 30) * self.damp; prior[~known] = self.phases(before * sign); P[~known] = self.phases((before + x) * sign)
        return None


if __name__ == "__main__":
    snr, since, trials = float(sys.argv[1]), float(sys.argv[2]), int(sys.argv[3]); seed0 = 100
    for spec in sys.argv[4:]:
        name, _, kv = spec.partition(":"); o = dict(thrifty=1., honest=.5, genie=0., loops=10., rounds=3., damp=1., step=0.)
        if kv: o.update({a.split("=")[0]: float(a.split("=")[1]) for a in kv.split(",")})
        m = Probe(128, 40., kind="8hs2", padding=False, thrifty=bool(o["thrifty"]), honest=o["honest"], genie=bool(o["genie"]), loops=int(o["loops"]), rounds=int(o["rounds"]), damp=o["damp"]); share = 1 - m.known.mean(); out, loops, scales = [], [], []; t0 = time.time()
        if o["step"]: m.tries = lambda step=o["step"], m=m: iter([round(t * m.rate) / m.rate for t in m.first * step ** np.arange(400) if t < m.seconds])
        for i in range(trials):
            rng = np.random.default_rng(seed0 + i); body = rng.bytes(128); m.truth = np.eye(8)[m.symbols(body)]; w = m.send(body); n = 2000 + len(w) + 400
            y = np.zeros(n, complex); y[2000:2000 + len(w)] = w; var = 8000 / 3000 / 10 ** (snr / 10); y += (rng.normal(size=n) + 1j * rng.normal(size=n)) * np.sqrt(var / 2)
            r = m.receive(y, since); ok = bool(r) and r[0] == body; out.append(r[1] if ok else np.nan)
            if ok: loops.append(m.last[0]); scales.append(m.last[1])
        t = np.nanmean(out); print(f"RESULT {name:10} {kv:40} SNR {snr}: read {np.sum(~np.isnan(out))} of {trials}, mean airtime {t:.2f} s (sd {np.nanstd(out):.2f}), {1048 / (t * m.rate * share):.3f} bit/data symbol, {1048 / t:.0f} bit/s; passes at the read {np.mean(loops):.1f}, scale {np.mean(scales):.2f}; {(time.time() - t0) / trials:.0f} s of work a signal", flush=True)
