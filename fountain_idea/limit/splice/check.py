"""The splice itself: constant power, width, and whether the receiver's tables rebuild the sent signal across the join."""
import sys; sys.path[:0] = ["limit", "explore"]
import numpy as np
from splice import modems, cpms
m = modems.t35(128); body = bytes(range(128)); x = m.send(body); v = m.symbols(body); print("power", abs(x).min(), abs(x).max(), "parts", [(p.kind, p.at / 8000, p.n) for p in m.parts], "join known", m.known[m.parts[1].k0 - 6:m.parts[1].k0 + 7].astype(int))
P = np.zeros((len(v), m.wide)); P[np.arange(len(v)), v] = 1; s = m.believed(P); j = m.dec // 2 + m.dec * np.arange(len(s)); z = x[j] * np.exp(1j * m.parts[0].twist * j); r = z * s.conj()
e = abs(z / (np.vdot(s, z) / abs(np.vdot(s, z))) - s); q = m.parts[1].m0; print("rebuild error: whole", e[6:].max(), "around the join", np.round(e[q - 4:q + 10], 4), "phase", np.angle(r[q - 50]), np.angle(r[q + 50]))
import compare; print("width", compare.shape.__doc__)
