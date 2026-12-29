"""Checksum of the empty word, and what send() leaves on the modem."""
import sys, pickle; sys.path.insert(0, "limit")
from referee import mods; import numpy as np, gmsk
print("crc of 128 zero bytes", gmsk.crc24(bytes(128)), " of 32", gmsk.crc24(bytes(32)))
for name in ("claimed", "newer", "today"):
    m = getattr(mods, name)(128); a = {k: pickle.dumps(v) for k, v in vars(m).items()}; c = pickle.dumps(vars(m.code)); m.send(np.random.default_rng(1).bytes(128))
    print(name, "changed by send:", [k for k, v in vars(m).items() if a.get(k) != pickle.dumps(v)], "code changed:", c != pickle.dumps(vars(m.code)), "first try", round(m.first, 3), "tries", len(list(m.tries())))
    if hasattr(m, "parts"): print("  parts", [(p.kind, p.at / 8000, p.n) for p in m.parts])
