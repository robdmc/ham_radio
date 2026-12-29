"""Checks: with variant 'now' the generalised receiver decodes exactly as the original without the rule, and the new codes share the first 5k sent bits."""
import time, numpy as np, lowcode as lc, cpm, gmsk
u = np.random.default_rng(0).integers(0, 2, 1048); o = gmsk.Code(1048, 30000)
for v in lc.VARIANTS: c = lc.Code(1048, 30000, v); print(v, c.N / 1048, np.array_equal(c.send(u)[:5240], o.send(u)[:5240]), np.array_equal(c.send(u), o.send(u)))
a, b = cpm.Cpm(128, 40., padding=False, thrifty=False), lc.Cpm()
for snr, since in ((-6, 3), (-12, 8.)):
    rng = np.random.default_rng(7); body = rng.bytes(128); w = a.send(body); n = 2000 + len(w) + 400; y = np.zeros(n, complex); y[2000:2000 + len(w)] = w; y += (rng.normal(size=n) + 1j * rng.normal(size=n)) * np.sqrt(8000 / 3000 / 10 ** (snr / 10) / 2)
    for m in (a, b): t0 = time.time(); r = m.receive(y, since); print(snr, r and (r[0] == body, r[1]), round(time.time() - t0, 1), "s")
print(b.trace)
