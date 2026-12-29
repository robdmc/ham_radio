"""The receiver as built against variants of itself, same signals and noise (white noise, steady channel, 128 bytes, padding off):
  thrifty / honest      the give-up rule and the scaling of soft bits, as in explore/cpm.py
  genie                 the path fit, the noise estimate and the echo removal are given the TRUE symbols (the search and decoder are not):
                        what the loop would do if the channel were known from the start, as it is on the model
  loops, rounds         passes of (listen, decode) per try and turbo rounds per pass (as built: 10 and 3)
  pfit                  how far the path refit trusts a symbol's own soft bits (1 as built; 0: only what the decoder says of the symbol from elsewhere)
  nheard=1              the noise estimate treats the refit beliefs as not drawn from this signal (consistent with pfit=0)
  auto=A                the weak-signal settings (pfit, damp, loops, more) apply only when the first soft bits claim under A bit each; else as built
  more=N                N further path refinements before the first decode (weak signal only when auto is set); stiff=F: fading rates the fit expects x F
  SEED0=n in the environment: first seed (default 100, the signals the variants were tuned on)
  damp                  what the decoder feeds back is scaled by this; pre: path refinements before the first decode (as built 2); run, every: known symbols
usage: probe.py SNR SINCE TRIALS variant [variant ...]     variant = name:key=value,key=value   e.g.  built  free:thrifty=0  genie:thrifty=0,genie=1
"""
import os, sys, time, numba as nb, numpy as np
sys.path.insert(0, "/Users/rob/rob/repos/ham_radio/fountain_idea/explore")
import cpm, pad
from cpm import crc24, known_bits, loud


class Probe(cpm.Cpm):
    def __init__(self, *a, genie=False, loops=10, rounds=3, damp=1., pfit=1., pre=2, nheard=False, auto=0., wscale=1., more=0, kno=1, temper=1., trust=.5, **k): super().__init__(*a, **k); self.wscale = wscale; self.more = more; self.kno, self.temper, self.trust = kno, temper, trust; self.genie, self.loops, self.rounds, self.damp, self.pfit, self.pre, self.nheard, self.auto, self.truth = genie, loops, rounds, damp, pfit, pre, nheard, auto, None

    def begin(self, y, n):
        M = self.M; quiet = y - loud(y, cpm.FS) if self.notch else y; tuning = self.tune(quiet, n); raw = self.cut(y, n, tuning); z = self.cut(quiet, n, tuning); known = self.known[:n]
        P = np.where(known[:, None], np.eye(M)[self.v[:n]], 1 / M); prior = P.copy(); Q, state = self.listen(z, P, prior, None, False)
        for _ in range(self.kno - 1): Q, state = self.listen(z, P, prior, state, False)      # the same known-symbols-only fit again, now with the noise level and the power per copy it found
        for _ in range(self.pre): g = Q ** self.trust * prior; Q, state = self.listen(z, g / g.sum(1, keepdims=True), prior, state)      # trust: as built .5
        return raw, P, prior, Q, state, self.heard

    def listen(self, z, P, prior, now=None, heard=True):
        """explore/cpm.py listen, plus: genie (true symbols for the fit), and wscale: the weights given to the search are multiplied by this
        (the front end keeps 3 samples a symbol of noise filtered to +-285 Hz, so likelihoods built sample by sample come out about 800/570 too sharp)."""
        if self.genie: P, heard = self.truth[:len(P)], True
        if self.wscale == 1.: return super().listen(z, P, prior, now, heard)
        from cpm import table, believed, moved, fit_path, smooth, search, maps, TAPS, NEAR
        N, X = len(z), table(self.kind); D = len(TAPS); far = np.ones(D, bool); far[NEAR] = False; total = np.mean(abs(z) ** 2)
        noise, strength, power = now or (np.full(N, total / 2), np.full(N, total / 2), np.full(D, total / D / 2))
        s = believed(P, X, self.L, self.spr); s = np.r_[s, np.zeros(N + 8)][:N + 8]; S = np.array([moved(s, v)[:N] for v in TAPS]).T; var = np.maximum(0, 1 - abs(s[:N]) ** 2)
        H = fit_path(z, S, 1 / (noise + strength * var), power, self.R); power = np.mean(abs(H) ** 2, 0); power = np.maximum(power, 1e-3 * power.sum())
        strength = np.sum(abs(H) ** 2, 1); left = abs(z - np.sum(H * S, 1)) ** 2 + (strength * var if heard else -strength * var); sure = np.ones(N) if heard else (1 - var) ** 2 + .02
        floor = .02 * total; mean = max(floor, np.sum(left * sure) / np.sum(sure)); noise = np.maximum((smooth(left * sure, 16) * 33 + mean * 4) / (smooth(sure, 16) * 33 + 4), .3 * mean) + .003 * strength
        seen = np.array([smooth(abs(S[:, i]) ** 2 / (noise + strength * var), self.reach) * (2 * self.reach + 1) for i in range(D)]).T; doubt = np.sum(1 / (1 / power + seen), 1)
        w = self.wscale / (noise + doubt + np.sum(abs(H[:, far]) ** 2, 1) * var)
        Q = search(z - np.sum(H[:, far] * S[:, far], 1), H[:, NEAR].copy(), w, X, prior, *maps(self.M, self.L), self.spr, TAPS[NEAR][0]); self.heard = np.sum(H * S, 1); return Q, (noise, strength, power)

    def attempt(self, y, n, loops=10, begun=None):
        """explore/cpm.py attempt with padding off, plus settings. auto=A: the weak-signal settings (pfit, damp, loops, pre) apply only when the first soft
        bits claim under A bit each; otherwise the try runs as built (pfit 1, damp 1, 10 passes, no extra refinements)."""
        code = self.code; raw, P, prior, Q, state, self.heard = begun or self.begin(y, n); P, prior = P.copy(), prior.copy(); known = self.known[:n]; d = int((~known).sum()); slot = code.order[:d * self.b].reshape(d, self.b); sign = 1 - 2 * self.flip[:d]; k = code.k; ext, before = np.zeros(k), np.zeros(slot.shape)
        count = lambda x: np.bincount(slot.ravel(), x.ravel(), 5 * k); scale, hx, hf = 1., [], []; pfit, damp, loops = self.pfit, self.damp, self.loops; loop = 0; z = lambda: raw - loud(raw - self.heard, self.R) if self.notch else raw
        def soft(scale):
            x = np.clip(self.bits(Q[~known], prior[~known]) * sign - before, -40, 40)
            if self.honest:
                for _ in range(2): scale = float(np.clip(scale * max(self.honesty(count(x * scale)), .05) ** self.honest, .3, 1))
                x = x * scale
            return x, scale
        while loop < loops:
            if loop: Q, state = self.listen(z(), P, prior, state, not self.nheard)
            x, scale = soft(scale)
            if loop == 0 and os.environ.get("HX"): print(f"      first soft bits claim {known_bits(x) / x.size:.3f} bit each at {n} symbols", flush=True)
            if self.auto and loop == 0:
                self.weak = known_bits(x) / x.size < self.auto
                if not self.weak: pfit, damp, loops = 1., 1., 10
                elif self.more:
                    for _ in range(self.more): g = Q ** .5 * prior; Q, state = self.listen(z(), g / g.sum(1, keepdims=True), prior, state)      # weak signal: refine the path further before the first decode
                    x, scale = soft(scale)
            if self.thrifty and loop == 2 and known_bits(x) < .8 * k: return None
            c = count(x); full, ext = code.soft(c, ext, self.rounds); b = np.packbits(full[:k] < 0).tobytes()
            if int.from_bytes(b[-3:], "big") == crc24(b[:-3]): self.last = (loop + 1, scale); return b[:-3]
            hx.append(known_bits(x) / k); hf.append(known_bits(full[:k]) / k)
            if loop == 0: enough = hx[0] * k >= .75 * k and scale >= .35
            if self.thrifty and not (enough and (loop < 2 or hf[-1] >= .85 or hf[-1] - min(hf[-3:]) >= .05 and hf[-1] >= max(hf) or hx[-1] - hx[-3] >= .05)): return None
            now = np.clip(full[slot], -30, 30); before = np.clip(now - x, -30, 30) * damp; prior[~known] = self.phases(before * sign); P[~known] = self.phases((before + pfit * x) * sign * (self.temper if pfit == 1. else 1.)); loop += 1
        return None


EDGE = cpm.EDGE


@nb.njit(cache=True, fastmath=True)
def search2(y, H, w, X, prior, old, new, spr, d0):
    """explore/cpm.py search, plus `loo`: the believed signal, sample by sample, from everything EXCEPT the samples of that symbol interval itself
    (forward message into the interval x prior of its new symbol x backward message out of it, the interval's own likelihood left out)."""
    n, M = prior.shape; K = X.shape[0]; D = H.shape[1]; G = np.empty((n, M, K), np.float32); A = np.zeros((n + 1, K)); A[0] = 1 / K; B = np.full(K, 1. / K); C = np.zeros(K); out = np.zeros((n, M)); rot = np.exp(-2j * np.pi * np.arange(M) / M)
    c = np.zeros(K, np.complex128); e = np.zeros(K); loo = np.zeros(n * spr, np.complex128); acc = np.zeros(spr, np.complex128)
    for k in range(n):
        c[:] = 0; e[:] = 0; top = -1e300
        for j in range(spr):
            m = k * spr + j
            if m >= len(y): continue
            for i in range(K):
                s = 0j
                for d in range(D): s += H[m, d] * X[i, j - d - d0 + EDGE]
                c[i] += w[m] * y[m] * s.conjugate(); e[i] += w[m] * (s.real ** 2 + s.imag ** 2)
        for r in range(M):
            for i in range(K): g = 2 * (c[i] * rot[r]).real - e[i]; G[k, r, i] = g; top = max(top, g)
        for r in range(M):
            for i in range(K): g = G[k, r, i] - top; G[k, r, i] = np.exp(g) if g > -70 else 0.; t = new[r, i]; A[k + 1, t] += A[k, old[r, i]] * G[k, r, i] * prior[k, t % M]
        A[k + 1] /= A[k + 1].sum() + 1e-300; A[k + 1] += 1e-25
    for k in range(n - 1, -1, -1):
        C[:] = 0; tot = 1e-300
        for r in range(M):
            acc[:] = 0
            for i in range(K):
                t = new[r, i]; a = A[k, old[r, i]]; p = prior[k, t % M]; g = G[k, r, i] * B[t]; out[k, t % M] += a * g; C[old[r, i]] += g * p; wl = a * p * B[t]; tot += wl
                for j in range(spr): acc[j] += wl * X[i, EDGE + j]
            zr = rot[r].conjugate()
            for j in range(spr): loo[k * spr + j] += acc[j] * zr
        for j in range(spr): loo[k * spr + j] /= tot
        out[k] /= out[k].sum() + 1e-300; B[:] = C / (C.sum() + 1e-300) + 1e-25
    return out, loo


class Loo(Probe):
    """Probe whose path and noise fits use, for every sample, the signal believed from everything except that symbol interval's own samples (search2),
    in place of beliefs that contain the sample's own noise. relook: search once more after the decoder's news before fitting (no lag, twice the search work)."""
    def __init__(self, *a, loo=True, relook=False, **k): super().__init__(*a, **k); self.use_loo, self.relook, self.loo, self.prev = loo, relook, None, None

    def begin(self, y, n): self.loo = self.prev = None; return super().begin(y, n)

    def listen(self, z, P, prior, now=None, heard=True):
        if not self.use_loo: return super().listen(z, P, prior, now, heard)
        from cpm import table, believed, moved, fit_path, smooth, maps, TAPS, NEAR
        N, X = len(z), table(self.kind); D = len(TAPS); total = np.mean(abs(z) ** 2); have = self.loo is not None and len(self.loo) == len(P) * self.spr
        noise, strength, power = now or (np.full(N, total / 2), np.full(N, total / 2), np.full(D, total / D / 2))
        if have and self.relook and self.prev is not None:      # the decoder has spoken since the last search: bring the leave-one-out beliefs up to date before fitting
            Hn, wn = self.prev; _, self.loo = search2(z, Hn, wn, X, prior, *maps(self.M, self.L), self.spr, TAPS[NEAR][0])
        if have: s, heard = self.loo, False
        else: s = believed(P, X, self.L, self.spr)
        s = np.r_[s, np.zeros(N + 8)][:N + 8]; S = np.array([moved(s, v)[:N] for v in TAPS]).T; var = np.maximum(0, 1 - abs(s[:N]) ** 2)
        H = fit_path(z, S, 1 / (noise + strength * var), power, self.R); power = np.mean(abs(H) ** 2, 0); power = np.maximum(power, 1e-3 * power.sum())
        strength = np.sum(abs(H) ** 2, 1); left = abs(z - np.sum(H * S, 1)) ** 2 + (strength * var if heard else -strength * var); sure = np.ones(N) if heard else (1 - var) ** 2 + .02
        floor = .02 * total; mean = max(floor, np.sum(left * sure) / np.sum(sure)); noise = np.maximum((smooth(left * sure, 16) * 33 + mean * 4) / (smooth(sure, 16) * 33 + 4), .3 * mean) + .003 * strength
        seen = np.array([smooth(abs(S[:, i]) ** 2 / (noise + strength * var), self.reach) * (2 * self.reach + 1) for i in range(D)]).T; doubt = np.sum(1 / (1 / power + seen), 1)
        w = self.wscale / (noise + doubt); Hn = H[:, NEAR].copy(); self.prev = (Hn, w)
        Q, self.loo = search2(z, Hn, w, X, prior, *maps(self.M, self.L), self.spr, TAPS[NEAR][0]); self.heard = np.sum(H * S, 1); return Q, (noise, strength, power)


if __name__ == "__main__":
    snr, since, trials = float(sys.argv[1]), float(sys.argv[2]), int(sys.argv[3]); seed0 = int(os.environ.get('SEED0', 100))
    for spec in sys.argv[4:]:
        name, _, kv = spec.partition(":"); o = dict(thrifty=1., honest=.5, genie=0., loops=10., rounds=3., damp=1., step=0., pfit=1., pre=2., run=5., every=40., nheard=0., auto=0., wscale=1., more=0., stiff=1., loo=0., relook=0.)
        if kv: o.update({a.split("=")[0]: float(a.split("=")[1]) for a in kv.split(",")})
        import gmsk; f = o['stiff']; gmsk.ALIKE = lambda d, f=f: .75 * np.exp(-2 * (np.pi * .25 * f * d) ** 2) + .25 * np.exp(-2 * (np.pi * .8 * f * d) ** 2); gmsk.drift.cache_clear()      # stiff: the fading rates the path fit expects, times this
        m = (Loo if o['loo'] else Probe)(128, 40., **(dict(relook=bool(o['relook'])) if o['loo'] else {}), kind="8hs2", padding=False, thrifty=bool(o["thrifty"]), honest=o["honest"], genie=bool(o["genie"]), loops=int(o["loops"]), rounds=int(o["rounds"]), damp=o["damp"], pfit=o["pfit"], pre=int(o["pre"]), nheard=bool(o["nheard"]), auto=o["auto"], wscale=o["wscale"], more=int(o["more"]), run=int(o["run"]), every=int(o["every"])); share = 1 - m.known.mean(); out, loops, scales = [], [], []; t0 = time.time()
        if o["step"]: m.tries = lambda step=o["step"], m=m: iter([round(t * m.rate) / m.rate for t in m.first * step ** np.arange(400) if t < m.seconds])
        for i in range(trials):
            rng = np.random.default_rng(seed0 + i); body = rng.bytes(128); m.truth = np.eye(8)[m.symbols(body)]; w = m.send(body); n = 2000 + len(w) + 400
            y = np.zeros(n, complex); y[2000:2000 + len(w)] = w; var = 8000 / 3000 / 10 ** (snr / 10); y += (rng.normal(size=n) + 1j * rng.normal(size=n)) * np.sqrt(var / 2)
            r = m.receive(y, since); ok = bool(r) and r[0] == body; out.append(r[1] if ok else np.nan)
            if ok: loops.append(m.last[0]); scales.append(m.last[1])
        t = np.nanmean(out); print(f"RESULT {name:10} {kv:40} SNR {snr}: read {np.sum(~np.isnan(out))} of {trials}, mean airtime {t:.2f} s (sd {np.nanstd(out):.2f}), {1048 / (t * m.rate * share):.3f} bit/data symbol, {1048 / t:.0f} bit/s; passes at the read {np.mean(loops):.1f}, scale {np.mean(scales):.2f}; seeds from {seed0}; {(time.time() - t0) / trials:.0f} s of work a signal", flush=True)
