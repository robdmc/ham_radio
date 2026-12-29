"""What limits the weak-signal loop late on: at pass N of `final_weak`'s loop (signals not yet read), the information per sent bit in the soft bits the search returns
  (a) with the fitted path and the decoder's feedback as they are;
  (b) with the path fitted from the true symbols, same feedback;
  (c) with the fitted path and no feedback at all (flat priors);
  (d) true-symbols path and no feedback;
  (e) fitted path, feedback scaled by the single factor that makes it most truthful (and the factor).
All with the same noise weights (the receiver's noise estimate, no allowance for path error), best single scaling of the result. Also: what the feedback claims and holds.
usage: endloop.py CHANNEL SNR AIRTIME TRIALS SEED0 N"""
import sys, numpy as np
sys.path.insert(0, "/Users/rob/rob/repos/ham_radio/fountain_idea/limit"); sys.path.insert(0, "/Users/rob/rob/repos/ham_radio/fountain_idea/explore")
import bench, path, look, gmsk
from gmsk import crc24
from fsnap import stream
from fsnap.stream import TAPS, NEAR, moved, search, table, maps
channel, snr, air, trials, seed0, N = sys.argv[1], float(sys.argv[2]), float(sys.argv[3]), int(sys.argv[4]), int(sys.argv[5]), int(sys.argv[6]); S = np.array([.1, .15, .2, .25, .3, .4, .5, .6, .7, .85, 1., 1.25, 1.5, 2., 3.])
def held(x, c, s=1.): return 1 - np.mean(np.log2(1 + np.exp(-np.clip((1 - 2 * c) * x * s, -50, 50))))
def best(x, c): return max(held(x, c, s) for s in S)
def claim(x): p = 1 / (1 + np.exp(np.minimum(abs(x), 40))); return np.mean(1 + p * np.log2(p) + (1 - p) * np.log2(1 - p))
m = path.final_weak(128); n = m.count(air); out = []
def again(z, H, noise, prior):
    """The search part of a look, with a given path and priors."""
    NN = len(z); w = 1 / noise; Q = np.zeros_like(prior); parts = list(m.heard_parts(len(prior)))
    for i, (p, k, ms) in enumerate(parts):
        if i + 1 == len(parts): ms = slice(ms.start, NN)
        ww = w[ms].copy(); a = (m.parts[0].twist - p.twist) * m.dec
        if i: bf = parts[i - 1][0]; ww[:(bf.L - 1) * bf.spr + TAPS[-1]] = 0
        if i + 1 < len(parts): ww[TAPS[0]:] = 0
        Q[k, :p.M] = search(z[ms] * m.turn[ms].conj(), H[ms][:, NEAR] * np.exp(-1j * a * TAPS[NEAR]), ww, table(p.kind), prior[k, :p.M].copy(), *maps(p.M, p.L), p.spr, TAPS[NEAR][0])
    return Q
for seed in range(seed0, seed0 + trials):
    body, y = look.signal(m, channel, snr, seed); end = int((.25 + m.when(n) / 8000 + .014) * 8000) - 120; yy = m.front(y)[:end]; raw, P, prior, Q, state, m.heard = m.begin(yy, n); P, prior = P.copy(), prior.copy(); flat = prior.copy()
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
    ext_of = lambda H, pr, bf: np.clip(m.bits(again(z, H, noise, pr), pr) * sign - bf, -40, 40)
    f = S[np.argmax([held(before, c, t) for t in S])]; pr2 = prior.copy(); m.phases(before * f * sign, pr2); zero = np.zeros(d)
    raw_fb = before / .8; tx = np.tanh(x / 2); fe = 1.      # the factor the receiver could find by itself: the feedback against the soft bits it was not made from
    for _ in range(6): tb = np.tanh(raw_fb * fe / 2); fe = float(np.clip(fe * max(np.sum(tx * tb) / (np.sum((tx * tb) ** 2) + 1e-9), .05) ** .5, .05, 1.5))
    fo = S[np.argmax([held(raw_fb, c, t) for t in S])]
    out.append([best(ext_of(m.lastH, prior, before), c), best(ext_of(Ht, prior, before), c), best(ext_of(m.lastH, flat, zero), c), best(ext_of(Ht, flat, zero), c), best(ext_of(m.lastH, pr2, before * f), c), f, claim(before), held(before, c), best(before, c), fe, fo])
o = np.mean(out, 0); print(f"{channel} {snr:g} dB, {air} s heard, pass {N}: {len(out)} of {trials} signals not yet read (seeds from {seed0}). Information per sent bit from the search:")
print(f"  (a) as it is {o[0]:.4f}   (b) true-symbols path {o[1]:.4f}   (c) no feedback {o[2]:.4f}   (d) true-symbols path, no feedback {o[3]:.4f}   (e) feedback scaled x{o[5]:.2f}: {o[4]:.4f}")
print(f"  feedback: claims {o[6]:.4f}, holds {o[7]:.4f} as it is, {o[8]:.4f} at its best scaling; undamped feedback: best factor x{o[10]:.2f}, factor found from agreement with the soft bits x{o[9]:.2f}", flush=True)
print("  per signal (best factor, found factor): " + " ".join(f"({a[10]:.2f}, {a[9]:.2f})" for a in out), flush=True)
