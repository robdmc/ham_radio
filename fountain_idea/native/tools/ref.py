# /// script
# requires-python = ">=3.11"
# dependencies = ["numpy", "scipy", "numba"]
# ///
"""Known answers from the Python modem (explore/), for the tests of the tx crate.   uv run native/tools/ref.py   (from fountain_idea/)"""
import hashlib, json, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent; sys.path.insert(0, str(HERE.parent.parent / "explore"))
import numpy as np, cpm, gmsk, stop, talk

sha = lambda a, d: hashlib.sha256(np.asarray(a).astype(d).tobytes()).hexdigest()
out = dict(rng={}, sizes={})
r = np.random.default_rng(7); out["rng"]["seed7"] = dict(ints8=r.integers(0, 8, 6).tolist(), one=int(r.integers(-10, 11)), perm10=r.permutation(10).tolist(), ints2=r.integers(0, 2, (3, 3)).ravel().tolist(), shuffled=r.permutation(np.arange(100, 120)).tolist(), big=r.integers(0, 1 << 20, 4).tolist())
out["rng"]["seed5_u8"] = np.random.default_rng(5).integers(0, 256, 9, np.uint8).tolist()
big = int.from_bytes(hashlib.sha256(b"x").digest()[:16], "big"); out["rng"]["wide_seed"] = dict(seed=str(big), ints8=np.random.default_rng(big).integers(0, 8, 12).tolist())
out["rng"]["seed0_perm"] = sha(np.random.default_rng(0).permutation(5000), "<u4")
out["crc24"] = [gmsk.crc24(b""), gmsk.crc24(b"123456789"), gmsk.crc24(bytes(range(256)))]
for s in talk.SIZES:
    m = talk.model(s); raw = bytes((i * 37 + s) % 256 for i in range(s)); b = talk.mask(raw); v = m.symbols(b); c = m.code
    u = np.unpackbits(np.frombuffer(b + gmsk.crc24(b).to_bytes(3, "big"), np.uint8)).astype(np.int64)
    out["sizes"][s] = dict(longest=max(16., s / 8.), n=len(v), nd=len(m.data), k=c.k, seconds=m.seconds, first=m.first, mask=b.hex() if s <= 32 else sha(np.frombuffer(b, np.uint8), "u1"), symbols=sha(v, "u1"), known=sha(m.known, "u1"), v=sha(m.v, "u1"),
                           data=sha(m.data, "<u4"), flip=sha(m.flip, "u1"), order=sha(c.order, "<u4"), perm=sha(c.perm, "<u4"), starts=sha(m.starts, "<u4"), starts8=m.starts[:8].tolist(), coded=sha(c.send(u), "u1"), symbols40=v[:40].tolist())
m = talk.model(8); w = m.send(talk.mask(bytes(range(8)))); at = [0, 1, 2, 29, 30, 31, 5000, 5001, 60000, 127979]; out["wave"] = dict(n=len(w), at=at, re=[float(w[i].real) for i in at], im=[float(w[i].imag) for i in at])
body = bytes(range(16)); out["stop"] = dict(call="aa1aa ", body=body.hex(), patterns=[stop.pattern("aa1aa ", body, k).tolist()[:24] for k in (0, 7, 15)], n=len(stop.pattern("AA1AA", body, 0)), wave_n=len(stop.reply("AA1AA", body, 0)))
json.dump(out, open(HERE.parent / "tx/tests/ref.json", "w"), indent=1); print("written")
