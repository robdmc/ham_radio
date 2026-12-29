"""Fading-rate choice from the known runs: the left-out error of each candidate, signal by signal. usage: cv.py CHANNEL SNR AIRTIME TRIALS SEED0"""
import sys, numpy as np
sys.path.insert(0, "/Users/rob/rob/repos/ham_radio/fountain_idea/limit"); sys.path.insert(0, "/Users/rob/rob/repos/ham_radio/fountain_idea/explore")
import bench, path, look
from fsnap import stream
channel, snr, air, trials, seed0 = sys.argv[1], float(sys.argv[2]), float(sys.argv[3]), int(sys.argv[4]), int(sys.argv[5]); cands = (.15, .3, .6, 1., 1.6, 2.5, 4.)
m = path.Path(128, 40., **path.FINAL); n = m.count(air); rows = []
for seed in range(seed0, seed0 + trials):
    body, y = look.signal(m, channel, snr, seed); yy = m.front(y); end = int((.25 + m.when(n) / 8000 + .014) * 8000) - 120; tuning = m.tune(yy[:end], n); z = m.cut(yy[:end], n, tuning); P = m.certain(n); prior = P.copy(); Q, st = m.listen(z, P, prior, None, False)
    for _ in range(2): Q, st = m.listen(z, P, prior, st, False)
    e, k = m.rates(z, P, st, cands); rows.append([e[f] - e[1.] for f in cands]); print(f"  seed {seed}: {k} known samples; error minus that of rate x1: " + " ".join(f"x{f}: {e[f] - e[1.]:+7.1f}" for f in cands), flush=True)
r = np.array(rows); print(f"{channel} {snr:g} dB {air} s: mean " + " ".join(f"x{f}: {v:+.1f}" for f, v in zip(cands, r.mean(0))) + "; best most often: " + str({cands[i]: int(c) for i, c in zip(*np.unique(r.argmin(1), return_counts=True))}))
