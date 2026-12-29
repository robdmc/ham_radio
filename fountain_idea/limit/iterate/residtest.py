"""Round 5 go / no-go: at pass N of `final_weak`'s weak-signal loop (signals not yet read), what the search returns, in information per sent bit (best single scaling),
  (i)   with the fitted path as today;
  (ii)  with the path fitted from the true symbols;
  (iii) with the fitted path and a residual state (resid.search_r), for each setting given.
Same noise weights for all (the receiver's noise estimate), same priors (the decoder's feedback as it stands). Go if (iii) recovers a third of the gap (i) -> (ii).
usage: residtest.py CHANNEL SNR AIRTIME TRIALS SEED0 N [phases,sizes,spread,move_per_second ...]    e.g. 12,3,.5,5  (sizes 1: 1.0 only; 3: .6 1 1.5); a fifth number: phase levels that many degrees apart about 0, no wrap, and sizes .8 1 1.25"""
import sys, time, numpy as np
sys.path.insert(0, "/Users/rob/rob/repos/ham_radio/fountain_idea/limit"); sys.path.insert(0, "/Users/rob/rob/repos/ham_radio/fountain_idea/explore")
import bench, path, look, gmsk, resid
from gmsk import crc24
from fsnap import stream
from fsnap.stream import TAPS, NEAR, moved, search, table, maps
channel, snr, air, trials, seed0, N = sys.argv[1], float(sys.argv[2]), float(sys.argv[3]), int(sys.argv[4]), int(sys.argv[5]), int(sys.argv[6]); S = np.array([.1, .15, .2, .25, .3, .4, .5, .6, .7, .85, 1., 1.25, 1.5, 2., 3.])
sets = [tuple(float(v) for v in a.split(",")) for a in sys.argv[7:]] or [(12, 3, .5, 5.)]
def held(x, c, s=1.): return 1 - np.mean(np.log2(1 + np.exp(-np.clip((1 - 2 * c) * x * s, -50, 50))))
def best(x, c): return max(held(x, c, s) for s in S)
m = path.final_weak(128); n = m.count(air); out = []; secs = np.zeros(len(sets) + 1); stats = []
def again(z, H, noise, prior, rs=None):
    NN = len(z); w = 1 / noise; Q = np.zeros_like(prior); parts = list(m.heard_parts(len(prior)))
    for i, (p, k, ms) in enumerate(parts):
        if i + 1 == len(parts): ms = slice(ms.start, NN)
        ww = w[ms].copy(); a = (m.parts[0].twist - p.twist) * m.dec
        if i: bf = parts[i - 1][0]; ww[:(bf.L - 1) * bf.spr + TAPS[-1]] = 0
        if i + 1 < len(parts): ww[TAPS[0]:] = 0
        args = (z[ms] * m.turn[ms].conj(), H[ms][:, NEAR] * np.exp(-1j * a * TAPS[NEAR]), ww, table(p.kind), prior[k, :p.M].copy(), *maps(p.M, p.L), p.spr, TAPS[NEAR][0])
        if rs is None: Q[k, :p.M] = search(*args)
        else: ph, sz, spread, mv, *st = rs; Q[k, :p.M] = resid.search_r(*args, *resid.grid(int(ph), (1.,) if sz == 1 else ((.6, 1., 1.5) if not st else (.8, 1., 1.25)) if sz == 3 else (.5, .75, 1., 1.4, 2.), spread, mv / p.rate, st[0] if st else None))[0]
    return Q
for seed in range(seed0, seed0 + trials):
    body, y = look.signal(m, channel, snr, seed); end = int((.25 + m.when(n) / 8000 + .014) * 8000) - 120; yy = m.front(y)[:end]; raw, P, prior, Q, state, m.heard = m.begin(yy, n); P, prior = P.copy(), prior.copy()
    u = np.unpackbits(np.frombuffer(body + crc24(body).to_bytes(3, "big"), np.uint8)).astype(np.int64); code = m.code; cb = code.send(u); d = sum(p.b * int((~m.known[s]).sum()) for p, s, _ in m.heard_parts(n))
    slot = code.order[:d]; sign = 1 - 2 * m.flip[:d]; before = np.zeros(d); count = lambda v: np.bincount(slot, v, code.N); look_ = lambda: raw - stream.loud(raw - m.heard, m.R) if m.notch else raw; scale = 1.; ext = None; k = code.k; ok = False
    def soft(scale):
        x = np.clip(m.bits(Q, prior) * sign - before, -40, 40)
        for _ in range(2): scale = float(np.clip(scale * max(m.honesty(count(x * scale)), .05) ** m.honest, .3, 1))
        return x * scale, scale
    for h in range(N + 1):
        if h: Q, state = m.listen(look_(), P, prior, state)
        x, scale = soft(scale)
        if h == 0:
            for _ in range(4): g = Q ** .5 * prior; Q, state = m.listen(look_(), g / g.sum(1, keepdims=True), prior, state)
            x, scale = soft(scale)
        if h == N: break
        full, ext = code.soft(count(x), ext, 3); b = np.packbits(full[:k] < 0).tobytes()
        if int.from_bytes(b[-3:], "big") == crc24(b[:-3]): ok = True; break
        now = np.clip(full[slot], -30, 30); before = np.clip(now - x, -30, 30) * .8; m.phases(before * sign, prior); m.phases(before * sign, P)
    if ok: continue
    z = look_(); NN = len(z); truth = np.eye(m.wide)[m.symbols(body)[:n]]; s = m.believed(truth); s = np.r_[s, np.zeros(NN + 8)][:NN + 8]; St = np.array([moved(s, v)[:NN] for v in TAPS]).T; noise = state[0]; Ht = gmsk.fit_path(z, St, 1 / noise, state[2], m.R); c = cb[:d]
    ext_of = lambda Qx: np.clip(m.bits(Qx, prior) * sign - before, -40, 40); t0 = time.time(); row = [best(ext_of(again(z, m.lastH, noise, prior)), c)]; secs[0] += time.time() - t0; row.append(best(ext_of(again(z, Ht, noise, prior)), c))
    for j, rs in enumerate(sets): t0 = time.time(); row.append(best(ext_of(again(z, m.lastH, noise, prior, rs)), c)); secs[j + 1] += time.time() - t0
    # (iv) the best common factor there could be: the true-symbols fit projected on the fitted path, moment by moment (smoothed over +-0.1 s); what a perfect residual state would know
    Hf = m.lastH; num = gmsk.smooth(np.sum(Ht * Hf.conj(), 1).real, 80) + 1j * gmsk.smooth(np.sum(Ht * Hf.conj(), 1).imag, 80); den = gmsk.smooth(np.sum(abs(Hf) ** 2, 1), 80) + 1e-12; row.append(best(ext_of(again(z, Hf * (num / den)[:, None], noise, prior)), c))
    row.append(1 - float(np.sum(abs(Ht - Hf * (num / den)[:, None]) ** 2) / np.sum(abs(Ht - Hf) ** 2)))      # share of the fit's error (in power) that a common factor can express
    r = num / den - 1; wt = den / den.mean(); ac = [abs(np.sum(wt[:-L] * r[:-L] * r[L:].conj())) / np.sum(wt * abs(r) ** 2) for L in (80, 160, 320, 640)]; stats.append([np.sum(wt * abs(r) ** 2) / np.sum(wt), np.median(abs(r) ** 2), *ac])
    out.append(row)
o = np.mean(out, 0); gap = o[1] - o[0]; print(f"{channel} {snr:g} dB, {air} s heard, pass {N}: {len(out)} of {trials} signals not yet read (seeds from {seed0}). Information per sent bit from the search:")
print(f"  (i) fitted path {o[0]:.4f} ({secs[0] / len(out):.2f} s a search)   (ii) true-symbols path {o[1]:.4f}   gap {gap:.4f}")
print(f"  (iv) fitted path times the best common factor (taken from the true-symbols fit): {o[-2]:.4f}, {100 * (o[-2] - o[0]) / gap:+.0f}% of the gap; a common factor can express {100 * o[-1]:.0f}% of the fit's error")
st = np.mean(stats, 0); print(f"       that best factor departs from 1 by {st[0]:.2f} in mean square (weighted by fitted strength; median {st[1]:.2f}) and is still alike after 0.1 / 0.2 / 0.4 / 0.8 s to {st[2]:.2f} / {st[3]:.2f} / {st[4]:.2f} / {st[5]:.2f}")
for j, rs in enumerate(sets): print(f"  (iii) residual state, phases {int(rs[0])}, sizes {int(rs[1])}, spread {rs[2]:g}, moves {rs[3]:g} a second{", " + format(rs[4], "g") + " degrees apart" if len(rs) > 4 else ""}: {o[2 + j]:.4f}, {100 * (o[2 + j] - o[0]) / gap:+.0f}% of the gap ({secs[j + 1] / len(out):.2f} s a search)", flush=True)
