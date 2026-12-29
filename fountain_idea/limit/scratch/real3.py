"""The receiver as built, in white noise on a steady channel: airtime it needs for a 128-byte message, as bits per data symbol."""
import sys, time
import numpy as np
sys.path.insert(0, "/Users/rob/rob/repos/ham_radio/fountain_idea/explore")
import cpm

snr, since, trials = float(sys.argv[1]), float(sys.argv[2]), int(sys.argv[3]); kind = sys.argv[4] if len(sys.argv) > 4 else "8hs2"
cpm.KINDS["4hs30"] = (4, 30, 10, cpm.KINDS["8hs2"][3], 2)
m = cpm.Cpm(128, 40., kind=kind, padding=False, thrifty="thrift" in sys.argv, honest=0. if "nohonest" in sys.argv else .5); share = 1 - m.known.mean(); out = []
for i in range(trials):
    rng = np.random.default_rng(100 + i); body = rng.bytes(128); w = m.send(body); n = 2000 + len(w) + 400
    y = np.zeros(n, complex); y[2000:2000 + len(w)] = w; var = 8000 / 3000 / 10 ** (snr / 10); y += (rng.normal(size=n) + 1j * rng.normal(size=n)) * np.sqrt(var / 2)
    t0 = time.time(); r = m.receive(y, since); ok = bool(r) and r[0] == body
    out.append(r[1] if ok else np.nan); print(f"  {snr} dB trial {i}: {'%.2f s' % r[1] if ok else 'not read'}  ({time.time() - t0:.0f} s of work)", flush=True)
t = np.nanmean(out); print(" ".join(sys.argv[4:]), f"SNR {snr}: read {np.sum(~np.isnan(out))} of {trials}, mean airtime {t:.2f} s, {1048 / t:.0f} bit/s with checksum, {1048 / (t * m.rate * share):.3f} bits per data symbol, airtimes {np.round(out, 2).tolist()}; known share {1 - share:.3f}")
