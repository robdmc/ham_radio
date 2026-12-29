"""stretch.py inside the loop: the soft bits the search hands the decoder at pass N of the weak-signal loop (as `final_weak` runs it), by fifths of fitted path strength:
claimed, held, best scaling per fifth; and how wrong the fitted path is in each fifth (error power of (fitted - true) path x true signal over the noise, true path = five
copies fitted to the true symbols). Signals that read before pass N are left out. usage: stretch2.py CHANNEL SNR AIRTIME TRIALS SEED0 N [variant in path.VARIANTS]"""
import sys, numpy as np
sys.path.insert(0, "/Users/rob/rob/repos/ham_radio/fountain_idea/limit"); sys.path.insert(0, "/Users/rob/rob/repos/ham_radio/fountain_idea/explore")
import bench, path, look, gmsk
from gmsk import crc24, known_bits
from fsnap import stream
from fsnap.stream import TAPS, moved
channel, snr, air, trials, seed0, N = sys.argv[1], float(sys.argv[2]), float(sys.argv[3]), int(sys.argv[4]), int(sys.argv[5]), int(sys.argv[6]); S = np.array([.1, .15, .2, .25, .3, .4, .5, .6, .7, .85, 1., 1.25, 1.5, 2., 3.])
def held(x, c, s=1.): return 1 - np.mean(np.log2(1 + np.exp(-np.clip((1 - 2 * c) * x * s, -50, 50))))
def claim(x): p = 1 / (1 + np.exp(np.minimum(abs(x), 40))); return np.mean(1 + p * np.log2(p) + (1 - p) * np.log2(1 - p))
name = next((a for a in sys.argv[7:] if a in path.VARIANTS), "final_weak"); m = path.VARIANTS[name](128); n = m.count(air); X, C, G, E, used = [], [], [], [], 0
for seed in range(seed0, seed0 + trials):
    body, y = look.signal(m, channel, snr, seed); end = int((.25 + m.when(n) / 8000 + .014) * 8000) - 120; yy = m.front(y)[:end]; raw, P, prior, Q, state, m.heard = m.begin(yy, n); P, prior = P.copy(), prior.copy()
    u = np.unpackbits(np.frombuffer(body + crc24(body).to_bytes(3, "big"), np.uint8)).astype(np.int64); code = m.code; cb = code.send(u); parts = [(p, int((~m.known[s]).sum())) for p, s, _ in m.heard_parts(n)]; d = sum(p.b * k for p, k in parts)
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
    used += 1; strength = state[1]; z = look_(); NN = len(z); truth = np.eye(m.wide)[m.symbols(body)[:n]]; s = m.believed(truth); s = np.r_[s, np.zeros(NN + 8)][:NN + 8]; St = np.array([moved(s, v)[:NN] for v in TAPS]).T
    Ht = gmsk.fit_path(z, St, 1 / state[0], state[2] if not isinstance(state[2], tuple) else state[2][0], m.R); err = abs(np.sum((m.lastH - Ht) * St, 1)) ** 2 / state[0] if hasattr(m, "lastH") else np.zeros(NN); g, e = [], []
    for p, kk, ms in m.heard_parts(n):
        need = (kk.stop - kk.start) * p.spr; st = np.r_[strength[ms.start:], np.full(need, strength[-1])][:need].reshape(-1, p.spr).mean(1); er = np.r_[err[ms.start:], np.zeros(need)][:need].reshape(-1, p.spr).mean(1); g.append(np.repeat(st[~m.known[kk]], p.b)); e.append(np.repeat(er[~m.known[kk]], p.b))
    X.append(x); C.append(cb[:d]); gg = np.concatenate(g); G.append(np.argsort(np.argsort(gg)) * 5 // len(gg)); E.append(np.concatenate(e))
X, C, G, E = np.concatenate(X), np.concatenate(C), np.concatenate(G), np.concatenate(E); one = max(held(X, C, s) for s in S); per = 0.
print(f"{name}: {channel} {snr:g} dB, {air} s heard, pass {N}: {used} of {trials} signals not yet read (seeds from {seed0})")
for b in range(5):
    kk = G == b; best = S[np.argmax([held(X[kk], C[kk], s) for s in S])]; top = max(held(X[kk], C[kk], s) for s in S); per += top * kk.mean()
    print(f"  strength fifth {b + 1}: claims {claim(X[kk]):.4f}, holds {held(X[kk], C[kk]):.4f}; best scaling x{best:g} -> {top:.4f}; path error over noise {np.mean(E[kk]):.3f}")
print(f"  all: claims {claim(X):.4f}, holds {held(X, C):.4f}; best single scaling {one:.4f}; best scaling per fifth {per:.4f} ({100 * (per / one - 1):+.1f}%)", flush=True)
