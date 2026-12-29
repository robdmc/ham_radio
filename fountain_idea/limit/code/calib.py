"""Are the soft bits as sure as they say? With the sent bits known: at each pass, the factor that would make them honest (best fit) beside the one the receiver chose,
the true information per sent bit after the best factor, and the same before any scaling. python calib.py SNR SECONDS TRIALS [variant]"""
import sys, numpy as np, lowcode as lc
from scipy.optimize import minimize_scalar
snr, sec, trials = float(sys.argv[1]), float(sys.argv[2]), int(sys.argv[3]); m = lc.Cpm(128, 60., variant=sys.argv[4] if len(sys.argv) > 4 else "now"); R = []
loss = lambda a, z: np.mean(np.logaddexp(0, -a * z)) / np.log(2)
keep = {}; orig = m.code.soft
def soft(L, e, r): keep["L"] = L; return orig(L, e, r)
m.code.soft = soft; bits0 = m.bits; seen = []
for i in range(trials):
    rng = np.random.default_rng(3000 + i); body = rng.bytes(128); w = m.send(body); n = 2000 + len(w) + 400; y = np.zeros(n, complex); y[2000:2000 + len(w)] = w; y += (rng.normal(size=n) + 1j * rng.normal(size=n)) * np.sqrt(8000 / 3000 / 10 ** (snr / 10) / 2); y = m.front(y)
    u = np.unpackbits(np.frombuffer(body + lc.crc24(body).to_bytes(3, "big"), np.uint8)).astype(np.int64); c = 1 - 2 * m.code.coded(u); ns = round(sec * m.rate); d = int((~m.known[:ns]).sum()) * 3; heard = np.unique(m.code.order[:d]); rows = []
    def soft(L, e, r): z = (L * c)[heard]; a = minimize_scalar(loss, (0, 3), args=(z,), bounds=(0, 5), method="bounded").x; f = orig(L, e, r); rows.append((a, 1 - loss(1, z), 1 - loss(a, z), 1 - loss(1, (f[0] * c)[:1048]))); return f
    m.code.soft = soft; m.attempt(y[:int((.25 + sec + .014) * 8000) - 120], ns)
    for q, r in enumerate(rows): R.append((q, m.trace[q][2], *r, m.trace[q][1]))
R = np.array(R); print("pass  receiver's scale | further factor needed | information as given, after the factor | message bits: true, claimed")
for q in range(10):
    v = R[R[:, 0] == q]
    if len(v): print(q, len(v), np.round(v[:, 1:].mean(0), 3))
