# /// script
# requires-python = ">=3.11"
# dependencies = ["numpy", "numba"]
# ///
"""Count letter patterns in train.txt, in the practice contacts of corpus.json (three times over) and in made-up openings that teach callsign, grid square and town habits (made.py). Callsigns in the texts are replaced, so nobody's is stored. Keep those seen at least LEAST times, then learn on held-out text how far to trust each kind. Writes model.bin (17 MB). Under a minute.

  uv run train.py [LEAST]       default 16
Fractions are used here, once; what comes out is whole numbers.
"""
import numpy as np, numba as nb, sys, pred, random, json
from case import natural
from made import swap, openings, contact, LONG
from pred import caller, NC, U, BB, VB, XB, WB, PB, mixh, ctx, ctxcase, bump, bucket
@nb.njit(parallel=True)      # not cached: numba would miss a change to bump() in pred.py
def count(t, C, A, Z):
    mask = U(C.shape[1] - 1)
    for k in nb.prange(NC):
        H = np.zeros(NC, U); G = np.zeros(NC, U)
        lock = False; who = U(0)
        for i in range(len(t)):
            if t[i] == 1: continue
            lock = t[i] == 2 or t[i] == 3 or (lock and t[i] != 0)
            who = caller(t, i, who)
            if k == NC - 1 and who == 0: continue
            w = t[max(0, i - 60):i + 1]; ctx(w, min(i, 60), H, who); c = t[i]; l = c + 32 if 65 <= c <= 90 else c; node = 1
            for b in range(6, -1, -1): y = (l >> b) & 1; bump(C[k], A[k], Z[k], mixh(H[k], U(node)), mask, y, 0); node = node * 2 + y
            if not lock and 97 <= l <= 122: ctxcase(w, min(i, 60), H, G); bump(C[k], A[k], Z[k], G[k], mask, int(c < 97), 0)
@nb.njit
def fill(CELL, C, A, Z, V):
    """put every pattern in the small table; when a bucket is full the most often seen stay"""
    seen = np.zeros(CELL.shape, np.int16); lost = 0
    for k in range(NC):
        for j in range(C.shape[1]):
            n = int(A[k, j]) + int(Z[k, j]); v = V[A[k, j], Z[k, j]]; b = (j >> 1) & ((1 << BB) - 1); w = 0
            if v == 0: continue
            for s in range(4):
                if CELL[b, s] == 0: w = s; break
                if seen[b, s] < seen[b, w]: w = s
            if CELL[b, w]:
                lost += 1
                if seen[b, w] >= n: continue
            CELL[b, w] = ((int(C[k, j]) >> VB) << VB) | v; seen[b, w] = n
    return lost
def values(A, Z):
    """squeeze every pair of counts into 63 codes: a bucket, and one of a few strengths of evidence. Returns the code of each pair, and each code's evidence and bucket."""
    a, z = np.meshgrid(np.arange(256), np.arange(256), indexing="ij"); x = np.log((z + .3) / (a + .3)); b = np.array([[bucket.py_func(i, j) for j in range(256)] for i in range(256)]); ok = a + z >= LEAST
    often = np.bincount(A.ravel().astype(np.int64) * 256 + Z.ravel(), minlength=65536).reshape(256, 256) + 1e-3; V = np.zeros((256, 256), np.int64); XS = np.zeros(64); BS = np.zeros(64); n = 1
    use = [c for c in range(16) if (ok & (b == c)).any()]; both = sum(c >= 8 for c in use); levels = (63 - 2 * (len(use) - both)) // both
    for c in use:
        g = ok & (b == c); r = x[g].max() + 1e-9; L = levels if c >= 8 else 2; q = np.minimum(L - 1, ((x + r) / (2 * r) * L).astype(int))
        for l in range(L):
            s = g & (q == l)
            if s.any(): V[s] = n; XS[n] = np.average(x[s], weights=often[s]); BS[n] = c; n += 1
    return V, np.round(XS * (1 << XB)).astype(np.int32), BS.astype(np.uint8)
if __name__ == "__main__":
    LEAST = int(sys.argv[1]) if len(sys.argv) > 1 else 16; r = random.Random(3)
    docs = open("train.txt").read().split("\1"); random.Random(0).shuffle(docs); n = len(docs) // 12; join = lambda v: pred.arr("\1".join("\0" + "\0".join(map(pred.lock, d.split("\0"))) + "\0" for d in v))
    docs = [swap([d], r, find=LONG)[0] for d in docs]; held = [x for d in docs[:n] for x in (d, contact(r))]
    extra = [natural(m) for _ in range(3) for v in json.load(open("corpus.json")).values() for t in v for m in swap([t], r)] + openings(r)
    C, A, Z = (np.zeros((NC, 1 << 23), d) for d in (np.uint16, np.uint8, np.uint8)); count(np.concatenate([join(docs[n:]), join(extra)]), C, A, Z)
    V, XS, BS = values(A, Z); CELL = np.zeros((1 << BB, 4), np.uint16); lost = fill(CELL, C, A, Z, V); print(f"{(CELL > 0).sum() / 1e6:.1f} million patterns kept, {lost / 1e6:.1f} million did not fit")
    LN = np.round((1 << XB) * np.log(np.arange(256) + .3)).astype(np.int32); SQ = np.round((1 << PB) / (1 + np.exp(-(np.arange(1538) - 768) / 64))).astype(np.int32)
    W = tuple(np.full((m, 2 * NC, 16), round(.12 * (1 << WB)), np.int32) for m in (24, 129)); h = join(held); T = pred.fresh(); c = np.zeros(len(h)); cut = len(h) * 4 // 5
    for lr, a, b in ((1311, 0, cut // 3), (524, 0, cut), (197, 0, cut), (197, cut, len(h))): c[:] = 0; pred.code(h[a:b], 1, (LN, SQ, XS, BS, CELL), T, W, lr, 0, np.zeros(0, np.uint8), c, True)
    print(f"on ham Q&A it has never seen: {c.sum() / (b - a):.2f} bits per character"); pred.write("model.bin", (LN, SQ, XS, BS, *W, CELL))
