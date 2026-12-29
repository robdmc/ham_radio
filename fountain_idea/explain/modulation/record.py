"""Records what index.html plays back: spectra of three ways to move the phase, and one message through the real receiver (explore/cpm.py), pass by pass.

  uv run --with numba --with scipy explain/modulation/record.py     puts fresh data into index.html, beside this file

The page makes everything else itself; its own reader matches cpm.search to 1e-7."""
import json, re, sys; from pathlib import Path; HERE = Path(__file__).parent; sys.path.insert(0, str(HERE.parents[1] / "explore"))
import numpy as np, cpm, paths, pad
from scipy.signal import welch
from cpm import Cpm, known_bits, crc24, table, believed, moved, smooth, TAPS, loud, FS
LEAD = .25

class Rec(Cpm):
    log = None
    def attempt(self, y, n, loops=10):                       # cpm.Cpm.attempt with notes taken; the decisions are the same
        self.Hs, self.Qs = [], []; code = self.code; raw, P, prior, Q, state, self.heard = self.begin(y, n); P, prior = P.copy(), prior.copy(); known = self.known[:n]; d = int((~known).sum()); slot = code.order[:d * self.b].reshape(d, self.b); sign = 1 - 2 * self.flip[:d]; k = code.k; ext, before = np.zeros(k), np.zeros(slot.shape)
        count = lambda x: np.bincount(slot.ravel(), x.ravel(), 5 * k); scale, hx, hf = 1., [], []; guess = pad.Prior(self.bytes) if self.padding else None; need = lambda: guess.need() if guess else k
        if guess: before = np.r_[guess.l, np.zeros(4 * k)][slot]; some = np.flatnonzero(before.any(1)); at = np.flatnonzero(~known)[some]; prior[at] = P[at] = self.phases((before * sign)[some])
        me = dict(n=n, passes=[], first=self.Hs[0], firstQ=self.Qs[0]); self.log.append(me); truth = np.unpackbits(np.frombuffer(self.body + crc24(self.body).to_bytes(3, "big"), np.uint8))
        for loop in range(loops):
            if loop: Q, state = self.listen(raw - loud(raw - self.heard, self.R) if self.notch else raw, P, prior, state)
            x = np.clip(self.bits(Q[~known], prior[~known]) * sign - before, -40, 40)
            for _ in range(2): scale = float(np.clip(scale * max(self.honesty(count(x * scale)), .05) ** self.honest, .3, 1))
            x = x * scale; read = Q * prior; read /= read.sum(1, keepdims=True)
            if loop == 2 and known_bits(x) < .8 * need(): me["end"] = "far too little"; return None
            c = count(x); heard = c[:k] + ext
            for _ in range(3): guess.weigh(heard); full, ext = code.soft(np.r_[c[:k] + guess.l, c[k:]], ext, 1); heard = full[:k] - guess.l
            b = np.packbits(full[:k] < 0).tobytes(); now = np.clip(full[slot], -30, 30); after = P.copy(); after[~known] = self.phases(now * sign)
            me["passes"].append(dict(read=read, after=after, wrong=int(np.sum((full[:k] < 0) != truth)), hold=known_bits(x) / k, H=self.H, tuning=self.tuning))
            if int.from_bytes(b[-3:], "big") == crc24(b[:-3]): me["end"] = "read"; return b[:-3]
            hx.append(known_bits(x) / k); hf.append(known_bits(full[:k]) / k)
            if loop == 0: enough = hx[0] * k >= .75 * need() and scale >= .35
            if not (enough and (loop < 2 or hf[-1] >= .85 or hf[-1] - min(hf[-3:]) >= .05 and hf[-1] >= max(hf) or hx[-1] - hx[-3] >= .05)): me["end"] = "gave up"; return None
            before = np.clip(now - x, -30, 30); prior[~known] = self.phases(before * sign); P[~known] = self.phases(now * sign)
        me["end"] = "ran out"; return None
    def tune(self, y, n): self.tuning = super().tune(y, n); return self.tuning
    def listen(self, *a, **k):
        real = cpm.fit_path
        def keep(*b, **c): self.H = real(*b, **c); self.Hs.append(self.H); return self.H
        cpm.fit_path = keep
        try: r = super().listen(*a, **k); self.Qs.append(r[0]); return r
        finally: cpm.fit_path = real

def run(seed, snr, size=128, path="measured"):
    rng = np.random.default_rng(seed); m = Rec(size, 16.); m.log = []; m.body = rng.bytes(size); x = m.send(m.body); through = paths.THROUGH[path](x, rng) if path != "steady" else np.r_[x, np.zeros(80)]
    clean = np.r_[np.zeros(int(LEAD * FS)), through, np.zeros(800)]; clean = clean / np.sqrt(np.mean(abs(through) ** 2)); s2 = 10 ** (-snr / 10) * 8000 / 3000
    y = clean + np.sqrt(s2 / 2) * (rng.normal(size=len(clean)) + 1j * rng.normal(size=len(clean))); r = m.receive(y); return m, y, clean, r


out = {}
# spectra: jumping, one-symbol glide, our two-symbol glide; widths as compare.shape measures them
rng = np.random.default_rng(0); v = rng.integers(0, 8, 60000)
def shaped(L):
    a = 2 * ((v - np.r_[0, v[:-1]]) % 8) - 7; x = np.zeros((len(v) + 2) * 30); x[:len(v) * 30:30] = a
    g = np.ones(1) if L == 0 else np.cos(np.pi * ((np.arange(L * 30) + .5) / (L * 30) - .5)); return np.exp(1j * np.pi / 8 * np.cumsum(np.convolve(x, g / g.sum())[:len(x)]))
assert np.allclose(shaped(2)[:len(v) * 30], cpm.wave("8hs2", v)[:len(v) * 30])
def width(w):
    fr, P = welch(w, FS, "hann", 1024, return_onesided=False, detrend=False); o = np.argsort(abs(fr)); a, p = abs(fr[o]), P[o]; c = np.cumsum(p); outside = np.maximum.accumulate(p[::-1])[::-1]
    ok = np.flatnonzero(np.r_[outside[1:], 0] <= c / np.arange(1, len(p) + 1) * 10 ** -2.6)[0]; return round(2 * a[ok]), round(2 * a[np.searchsorted(c, .99 * c[-1])])
for name, L in (("one", 1), ("two", 2)):
    w = shaped(L); fr, P = welch(w, FS, "hann", 512, return_onesided=False, detrend=False); o = np.argsort(fr); keep = abs(fr[o]) <= 2000; p = 10 * np.log10(P[o] / P.max())[keep]
    print(name, "26 dB, 99%:", width(w)); out[name] = dict(db=p.round(1).tolist(), width=width(w))
out["hz"] = fr[o][keep].round(1).tolist()
# the same message and path at several strengths
def one(s): m, y, clean, r = run(5, s); assert r[0] == m.body; return s, m, clean, r
runs = [one(s) for s in (0, -3, -6, -9, -12)]
out["tries"] = {str(s): dict(at=[round(a["n"] / m.rate, 2) for a in m.log], passes=[len(a["passes"]) for a in m.log], sent=round(float((~m.known[:m.log[-1]["n"]]).sum() * 3 / m.code.k), 2)) for s, m, _, _ in runs}
k = runs[0][1].code.k; out["code"] = dict(bits=k, message=k - 24, first=k + 2 * len(range(0, k, k // max(1, k // 24))), all=5 * k)       # how gmsk.Code orders the stream: the message and a few checks, the rest of the first checks, the second checks, then everything again
for s, m, _, r in runs: print(s, "read at", round(r[1], 2), "s after", len(m.log), "tries; passes in each:", "".join(str(len(a["passes"]) % 10) for a in m.log), "sent per message bit", out["tries"][str(s)]["sent"])
_, m, clean, r = runs[2]; a = m.log[-1]; n = a["n"]; true = m.symbols(m.body)[:n]; known = m.known[:n]
X = table("8hs2"); s = believed(np.eye(8)[true], X, 2, 3); s = np.r_[s, np.zeros(16)]; end = int((.25 + n / m.rate + .014) * FS) - 120
def gain(z): N = min(len(z), 3 * n); return smooth(z[:N] * s[:N].conj(), 16)
tuning = a["passes"][-1]["tuning"]; z = m.cut(m.front(clean)[:end], n, tuning); S = np.array([moved(s, t) for t in TAPS]).T
def fitted(H): N = min(len(H), 3 * n); return smooth(np.sum(H[:N] * S[:N], 1) * s[:N].conj(), 16)
gt = gain(z); est = [fitted(a["first"])] + [fitted(p["H"]) for p in a["passes"]]; g1, g5 = est[0], est[-1]; step = 12; pick = lambda g: [[round(float(x.real), 3), round(float(x.imag), 3)] for x in g[::step]]
rng_y = m.cut(m.front(clean)[:end], n, tuning)
out["path"] = dict(seconds=n / m.rate, dt=step / 800, true=pick(gt), est=[pick(g) for g in est], runs=[[int(i), int(j)] for i, j in zip(np.flatnonzero(np.diff(np.r_[0, known.astype(int)]) == 1), np.flatnonzero(np.diff(np.r_[known.astype(int), 0]) == -1) + 1)])
err = lambda g: np.sqrt(np.mean(abs(g - gt[:len(g)]) ** 2) / np.mean(abs(gt) ** 2)); out["path"]["err"] = [round(float(err(g)), 3) for g in est]; print("path error, known symbols only, then each pass:", out["path"]["err"])
out["path"]["twist"] = [round(float(np.degrees(np.sqrt(np.mean(np.angle(g * gt[:len(g)].conj()) ** 2)))), 1) for g in est]; out["path"]["ratio"] = [round(float(np.sqrt(np.mean(abs(g) ** 2) / np.mean(abs(gt[:len(g)]) ** 2))), 3) for g in est]; print("twist error, degrees:", out["path"]["twist"], "strength, fitted over true:", out["path"]["ratio"])
# a stretch of symbols, how sure the reader is and the decoder is after each pass
starts = [i for i, _ in out["path"]["runs"]]; at = starts[len(starts) // 2] - 17; L = 40
first = a["firstQ"] * np.where(known[:, None], np.eye(8)[true], 1 / 8); first = first / first.sum(1, keepdims=True)
P = a["passes"]; print("passes", [p["wrong"] for p in P]); print("right phase is the likeliest, share of data symbols, reader:", [round(float(np.mean(p["read"][~known].argmax(1) == true[~known])), 3) for p in P], "decoder:", [round(float(np.mean(p["after"][~known].argmax(1) == true[~known])), 3) for p in P])
out["run"] = dict(true=true[at:at + L].tolist(), known=known[at:at + L].astype(int).tolist(), wrong=[p["wrong"] for p in P], bits=m.code.k,
    read=[np.round(p["read"][at:at + L] * 100).astype(int).tolist() for p in P], after=[np.round(p["after"][at:at + L] * 100).astype(int).tolist() for p in P], right=[int(np.sum(p["read"][at:at + L].argmax(1) == true[at:at + L])) for p in P],
    held=[round(float(np.mean(p["after"][~known].argmax(1) == true[~known])), 3) for p in P], sent=int((~known).sum() * 3),
    first=np.round(first[at:at + L] * 100).astype(int).tolist(), firstShare=round(float(np.mean(first[~known].argmax(1) == true[~known])), 3),
    share=[round(float(np.mean(p["read"][~known].argmax(1) == true[~known])), 3) for p in P])
print("window right", out["run"]["right"], "of", L, "known in window", sum(out["run"]["known"]))
# hard jumps, sampled fast enough to hold them; widths by both readings of the 26 dB rule
R = 800 / 3; f = np.arange(1, 4_000_001) * .1; p = np.sinc(f / R) ** 2 / R; c = 2 * np.cumsum(p) * .1 + p[0] * .1      # density, power within +-f (total 1)
outside = np.maximum.accumulate(p[::-1])[::-1]; dens = 2 * f[np.flatnonzero(outside <= c / (2 * f) * 10 ** -2.6)[0]]; total = 2 * f[np.flatnonzero(1 - c <= c * 10 ** -2.6)[0]]; peak = 2 * f[np.flatnonzero(outside <= p[0] * 10 ** -2.6)[0]]
print("density reading %.1f kHz, total power reading %.1f kHz, 26 dB below the peak %.2f kHz" % (dens / 1e3, total / 1e3, peak / 1e3))
hz = np.array(out["hz"]); fs = 64000; v = np.random.default_rng(0).integers(0, 8, 60000); w = np.repeat(np.exp(2j * np.pi * v / 8), 240); fr, P = welch(w, fs, "hann", 4096, return_onesided=False, detrend=False)
o = np.argsort(fr); out["jump"] = dict(db=np.round(np.interp(hz, fr[o], 10 * np.log10(P[o] / P.max())), 1).tolist(), width=[round(total), round(dens)])
page = HERE / "index.html"; html = page.read_text(); new, n = re.subn(r"const DATA = .*;\n", lambda _: "const DATA = " + json.dumps(out, separators=(",", ":")) + ";\n", html, count=1); assert n == 1; page.write_text(new); print("written to", page)
