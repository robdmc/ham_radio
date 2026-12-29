"""receive_on (each try carries on from the last) on given signals: python onward.py SNR SINCE STEP SEEDS VARIANT PASSES FRESH"""
import sys, time, numpy as np, lowcode as lc
snr, since, step = map(float, sys.argv[1:4]); a, b = map(int, sys.argv[4].split(":")); variant, passes, fresh = sys.argv[5], int(sys.argv[6]), int(sys.argv[7]); m = lc.Cpm(128, 60., variant=variant, step=step); T, W = [], []; t0 = time.time()
for i in range(a, b):
    rng = np.random.default_rng(i); body = rng.bytes(128); w = m.send(body); n = 2000 + len(w) + 400; y = np.zeros(n, complex); y[2000:2000 + len(w)] = w; y += (rng.normal(size=n) + 1j * rng.normal(size=n)) * np.sqrt(8000 / 3000 / 10 ** (snr / 10) / 2)
    r = m.receive_on(y, since, passes, fresh); T.append(r[1] if r and r[0] == body else np.nan); W.append(m.work)
print(*sys.argv[1:], "mean", np.mean(T), "work", np.mean(W), "seconds", round(time.time() - t0), np.round(T, 2).tolist(), flush=True)
