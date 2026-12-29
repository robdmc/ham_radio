"""Pass by pass inside one try of the receiver, at a fixed airtime: the TRUE information per sent bit in the soft bits the search hands the decoder,
what they claim, and the true information in what the decoder feeds back; as built, and with the path fitted from the true symbols (genie).
usage: trace.py SNR AIRTIME TRIALS [key=value ...]   (keys as probe.py: honest, loops, rounds, damp; stiff=F multiplies the fading rates the path fit expects by F;
pfit=F: the path refit trusts a symbol's own soft bits by F (1 as built, 0: only what the decoder says of it from elsewhere); genie=0|1|2: as built, true path, both; pre=N: path refinements before the first decode)"""
import sys, numpy as np
sys.path.insert(0, "/Users/rob/rob/repos/ham_radio/fountain_idea/explore")
import cpm, gmsk, probe, model
from cpm import crc24, known_bits, loud
snr, air, trials = float(sys.argv[1]), float(sys.argv[2]), int(sys.argv[3]); o = dict(honest=.5, loops=10., rounds=3., damp=1., stiff=1., pfit=1., genie=2., pre=2., own=1.); o.update({a.split("=")[0]: float(a.split("=")[1]) for a in sys.argv[4:]})
if o["stiff"] != 1.: f = o["stiff"]; gmsk.ALIKE = lambda d: .75 * np.exp(-2 * (np.pi * .25 * f * d) ** 2) + .25 * np.exp(-2 * (np.pi * .8 * f * d) ** 2)


class Trace(probe.Probe):
    def begin(self, y, n):
        M = self.M; quiet = y - loud(y, cpm.FS) if self.notch else y; tuning = self.tune(quiet, n); raw = self.cut(y, n, tuning); z = self.cut(quiet, n, tuning); known = self.known[:n]
        P = np.where(known[:, None], np.eye(M)[self.v[:n]], 1 / M); prior = P.copy(); Q, state = self.listen(z, P, prior, None, False)
        for _ in range(int(o["pre"])): g = Q ** .5 * prior; Q, state = self.listen(z, g / g.sum(1, keepdims=True), prior, state)
        return raw, P, prior, Q, state, self.heard

    def attempt(self, y, n, loops=10, begun=None):
        code = self.code; raw, P, prior, Q, state, self.heard = begun or self.begin(y, n); P, prior = P.copy(), prior.copy(); known = self.known[:n]; d = int((~known).sum()); slot = code.order[:d * self.b].reshape(d, self.b); sign = 1 - 2 * self.flip[:d]; k = code.k; ext, before = np.zeros(k), np.zeros(slot.shape)
        count = lambda x: np.bincount(slot.ravel(), x.ravel(), 5 * k); scale = 1.; cb = self.cb[:d * self.b].reshape(d, self.b); log = []
        for loop in range(self.loops):
            if loop: Q, state = self.listen(raw - loud(raw - self.heard, self.R) if self.notch else raw, P, prior, state)
            x = np.clip(self.bits(Q[~known], prior[~known]) * sign - before, -40, 40)
            if self.honest:
                for _ in range(2): scale = float(np.clip(scale * max(self.honesty(count(x * scale)), .05) ** self.honest, .3, 1))
                x = x * scale
            c = count(x); full, ext = code.soft(c, ext, self.rounds); b = np.packbits(full[:k] < 0).tobytes(); ok = int.from_bytes(b[-3:], "big") == crc24(b[:-3])
            now = np.clip(full[slot], -30, 30); before = np.clip(now - x, -30, 30) * self.damp; log.append((model.info(x, cb), known_bits(x) / x.size, model.info(before, cb), known_bits(before) / x.size, scale, float(ok)))
            if ok: break
            prior[~known] = self.phases(before * sign); P[~known] = self.phases((before + PFIT * x) * sign)
        self.log = log + [log[-1]] * (self.loops - len(log)); return b[:-3] if ok else None


PFIT = o['pfit']
for genie in ((0, 1) if o['genie'] == 2 else (int(o['genie']),)):
    m = Trace(128, 40., kind="8hs2", padding=False, thrifty=False, honest=o["honest"], genie=bool(genie), loops=int(o["loops"]), rounds=int(o["rounds"]), damp=o["damp"]); n = round(air * m.rate); logs = []
    for i in range(trials):
        rng = np.random.default_rng(100 + i); body = rng.bytes(128); m.truth = np.eye(8)[m.symbols(body)]; u = np.unpackbits(np.frombuffer(body + crc24(body).to_bytes(3, "big"), np.uint8)).astype(np.int64); m.cb = m.code.send(u)
        w = m.send(body); N = 2000 + len(w) + 400; y = np.zeros(N, complex); y[2000:2000 + len(w)] = w; var = 8000 / 3000 / 10 ** (snr / 10); y += (rng.normal(size=N) + 1j * rng.normal(size=N)) * np.sqrt(var / 2)
        y = m.front(y); end = int((.25 + air + .014) * cpm.FS) - 120; m.attempt(y[:end], n); logs.append(m.log)
    L = np.mean(logs, 0); print(f"{'GENIE path' if genie else 'as built  '} SNR {snr}, {air} s heard, {trials} signals, settings {sys.argv[4:]}: read {int(np.sum([l[-1][5] for l in logs]))} of {trials}")
    print("   pass:                      " + " ".join(f"{i:6d}" for i in range(len(L)))); 
    for j, name in enumerate(("search -> decoder, true    ", "search -> decoder, claimed ", "decoder -> search, true    ", "decoder -> search, claimed ", "scale                      ", "read by this pass (share)  ")): print(f"   {name}" + " ".join(f"{v:6.3f}" for v in L[:, j]), flush=True)
