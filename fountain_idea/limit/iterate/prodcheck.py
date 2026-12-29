"""Does the 2-phase signal squared follow the model? With the path fitted from the true symbols: z[m]^2 against sum H H R, sample by sample, in the 2-phase part."""
import sys, numpy as np
sys.path.insert(0, "/Users/rob/rob/repos/ham_radio/fountain_idea/limit"); sys.path.insert(0, "/Users/rob/rob/repos/ham_radio/fountain_idea/explore")
import bench, path, look, gmsk
from fsnap.stream import TAPS, moved
channel, snr, air, seed = sys.argv[1], float(sys.argv[2]), float(sys.argv[3]), int(sys.argv[4])
m = path.Path(128, 40., **path.FINAL); n = m.count(air); body, y = look.signal(m, channel, snr, seed); truth = np.eye(m.wide)[m.symbols(body)[:n]]
yy = m.front(y); end = int((.25 + m.when(n) / 8000 + .014) * 8000) - 120; tuning = m.tune(yy[:end], n); z = m.cut(yy[:end], n, tuning); N = len(z)
s = m.believed(truth); s = np.r_[s, np.zeros(N + 8)][:N + 8]; S = np.array([moved(s, v)[:N] for v in TAPS]).T; H = gmsk.fit_path(z, S, np.ones(N), np.full(5, .2), m.R); x = np.sum(H * S, 1); noise = np.full(N, np.mean(abs(z - x) ** 2))
A2, t2, w2 = m.products(z, H, noise, np.ones(N), n); i = np.flatnonzero(w2 > 0); q = t2[i] - z[i] ** 2
print(f"{channel} {snr} dB seed {seed}: 2-phase samples {len(i)}; noise {noise[0]:.3f}, strength {np.mean(abs(x[i]) ** 2):.3f}; per copy {np.round(np.mean(abs(H[i]) ** 2, 0), 3)}")
print(f"  z^2 on model: {np.sum(z[i] ** 2 * q.conj()) / np.sum(abs(q) ** 2):.3f} (1 if the model holds); true x^2 on model: {np.sum(x[i] ** 2 * q.conj()) / np.sum(abs(q) ** 2):.3f}; mean |model| {np.mean(abs(q)):.3f}, mean |x|^2 {np.mean(abs(x[i]) ** 2):.3f}")
