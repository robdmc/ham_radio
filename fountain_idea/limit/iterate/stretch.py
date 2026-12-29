"""Are the first soft bits equally honest in strong and weak stretches of a fading path? `final_weak` receiver, signals as limit/bench.py makes them.
Each sent bit is put in one of five classes by the fitted strength of the path at its symbol (fifths of the signal, weakest first). Per class: what the soft bits
claim (after the receiver's one global scaling), what they truly hold at that scaling, and the scaling that would serve that class best.
Last line: information per sent bit with one scaling for all (best single one) against the best scaling per class: what perfect stretch-by-stretch scaling could add.
usage: stretch.py CHANNEL SNR AIRTIME TRIALS SEED0 [passes]     passes: looks at the soft bits after this many decoder passes of the loop instead of at the first decode (0)"""
import sys, numpy as np
sys.path.insert(0, "/Users/rob/rob/repos/ham_radio/fountain_idea/limit"); sys.path.insert(0, "/Users/rob/rob/repos/ham_radio/fountain_idea/explore")
import bench, path, look
from gmsk import crc24, known_bits
channel, snr, air, trials, seed0 = sys.argv[1], float(sys.argv[2]), float(sys.argv[3]), int(sys.argv[4]), int(sys.argv[5]); S = np.array([.1, .15, .2, .25, .3, .4, .5, .6, .7, .85, 1., 1.25, 1.5, 2., 3.])
def held(x, c, s=1.): return 1 - np.mean(np.log2(1 + np.exp(-np.clip((1 - 2 * c) * x * s, -50, 50))))
def claim(x): p = 1 / (1 + np.exp(np.minimum(abs(x), 40))); return np.mean(1 + p * np.log2(p) + (1 - p) * np.log2(1 - p))
name = next((a for a in sys.argv[6:] if a in path.VARIANTS), "final_weak"); m = path.VARIANTS[name](128); n = m.count(air); X, C, G = [], [], []
for seed in range(seed0, seed0 + trials):
    body, y = look.signal(m, channel, snr, seed); end = int((.25 + m.when(n) / 8000 + .014) * 8000) - 120; raw, P, prior, Q, state, _ = m.begin(m.front(y)[:end], n)
    u = np.unpackbits(np.frombuffer(body + crc24(body).to_bytes(3, "big"), np.uint8)).astype(np.int64); cb = m.code.send(u); d = sum(p.b * int((~m.known[s]).sum()) for p, s, _ in m.heard_parts(n)); sign = 1 - 2 * m.flip[:d]
    x = np.clip(m.bits(Q, prior) * sign, -40, 40); count = lambda v: np.bincount(m.code.order[:d], v, m.code.N); scale = 1.
    for _ in range(2): scale = float(np.clip(scale * max(m.honesty(count(x * scale)), .05) ** m.honest, .3, 1))
    strength = state[1]; g = []                              # fitted strength at each data symbol, repeated for its bits
    for p, k, ms in m.heard_parts(n):
        need = (k.stop - k.start) * p.spr; st = np.r_[strength[ms.start:], np.full(need, strength[-1])][:need].reshape(-1, p.spr).mean(1); g.append(np.repeat(st[~m.known[k]], p.b))
    X.append(x * scale); C.append(cb[:d]); gg = np.concatenate(g); G.append(np.argsort(np.argsort(gg)) * 5 // len(gg))      # fifths within the signal
X, C, G = np.concatenate(X), np.concatenate(C), np.concatenate(G); one = max(held(X, C, s) for s in S); per = 0.
print(f"{name}: {channel} {snr:g} dB, {air} s heard, {trials} signals from seed {seed0}; {len(X)} sent bits")
for b in range(5):
    k = G == b; best = S[np.argmax([held(X[k], C[k], s) for s in S])]; top = max(held(X[k], C[k], s) for s in S); per += top * k.mean()
    print(f"  strength fifth {b + 1}: claims {claim(X[k]):.4f}, holds {held(X[k], C[k]):.4f} bit per sent bit; best scaling for this fifth x{best:g} -> {top:.4f}")
print(f"  all: claims {claim(X):.4f}, holds {held(X, C):.4f}; best single scaling {one:.4f}; best scaling per fifth {per:.4f} ({100 * (per / one - 1):+.1f}%)", flush=True)
