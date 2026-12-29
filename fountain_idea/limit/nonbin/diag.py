"""One reception at a fixed airtime, pass by pass: what the new code and the turbo code see in the real receiver. usage: diag.py SNR SECONDS SEED [steady]"""
import sys, numpy as np, modems, rx, lowcode as lc
from cpm import FS
snr, t, seed = float(sys.argv[1]), float(sys.argv[2]), int(sys.argv[3])
if "steady" in sys.argv: modems._steady()
for name, m in (("nb64 weak loop", rx.NbCpm(128, 40., g=2, loops=16)), ("nb64 weak loop 40 passes", rx.NbCpm(128, 40., g=2, loops=16, weakmost=40)), ("nb64 weak loop 40 passes, feedback 1", rx.NbCpm(128, 40., g=2, loops=16, weakmost=40, weakback=1.)), ("nb64 plain loop 40", rx.NbCpm(128, 40., g=2, loops=40, weak=0.)), ("turbo g11", lc.Cpm(128, 40., variant="g11", rule=None, loops=16, weakfix=.25))):
    rng = np.random.default_rng(seed); body = rng.bytes(128); w = m.send(body); n = 2000 + len(w) + 400; y = np.zeros(n, complex); y[2000:2000 + len(w)] = w; var = 8000 / 3000 / 10 ** (snr / 10); y += (rng.normal(size=n) + 1j * rng.normal(size=n)) * np.sqrt(var / 2)
    if hasattr(m, "nb"): u = np.unpackbits(np.frombuffer(body + rx.crc24(body).to_bytes(3, "big"), np.uint8)).astype(np.int64); m.truth = m.nb.encode(u)
    y = m.front(y); end = int((.25 + t + .014) * FS) - 120; r = m.attempt(y[:end], round(t * m.rate)); print(name, "READ" if r == body else "not read", "after", len(m.trace), "passes"); print("   ", " | ".join(" ".join(f"{v:.2f}" for v in h) for h in m.trace))
