# /// script
# requires-python = ">=3.11"
# dependencies = ["numpy", "numba"]
# ///
"""Our compressor on test.json: bits per character. Contacts are written three ways (Proper, ALL CAPITALS, no capitals) with real callsigns that were held back from training, and each is tested with that source left out of the examples it has read. Every message must decode exactly."""
import json, pred, time
from case import natural
from made import swap, held, place, D as stations
import random
D = json.load(open("test.json")); Q = {s: swap([natural(m) for m in v], random.Random(s)) for s, v in D["qso"].items()}      # to read as examples: made-up callsigns
T = [{s: swap([natural(m) for m in v], random.Random(s + str(k)), held) for s, v in D["qso"].items()} for k in range(4)]      # to be tested: real callsigns held back from training, four draws
STYLE = {"Proper": str, "ALL CAPS": str.upper, "no caps": str.lower}; R = {}
rate = lambda v: 8 * sum(b for _, b in v) / sum(a for a, _ in v)
def size(P, m): c = P.copy().send(m); assert P.copy().take(c) == m, m; return len(m), len(c)
def examples(M, leave=None):
    P = M.copy()
    for s in Q:
        if s != leave:
            for m in Q[s]: P.read(m)
    return P
if __name__ == "__main__":
    t = time.time(); M = pred.load(); E = examples(M)
    for s in Q:
        P = examples(M, s)
        for y, g in STYLE.items():
            for S in T:
                A, B = P.copy(), P.copy()
                for m in map(g, S[s]):
                    c = A.send(m); assert B.take(c) == m, m
                    R.setdefault(f"{y}, first message", {}).setdefault(s, []).append(size(P, m)); R.setdefault(f"{y}, remembering", {}).setdefault(s, []).append((len(m), len(c)))
    big = "\n\n".join(D["pages"][1:11]); R["plain-English line"] = {"": [size(E, m) for m in D["chat"]]}; R["page"] = {"": [size(E, m) for m in D["pages"]]}; R["ten pages"] = {"": [size(E, big)]}
    r = random.Random(3); H = [c for c, _ in stations()["held"] if c in stations()["grid"]]; B = {}
    def cost(n, m, p): k = E.copy().read(m); i = m.rindex(p); B.setdefault(n, []).append(k[i:i + len(p)].sum())
    for x in r.sample(H, 400):
        q, t2 = place(x, r); q = q[:4]; h = f"K5ZZ de {x}. Good evening, "; cost("callsign", f"{x} de K5ZZ. Good evening", x); cost("grid square", h + f"name is Pat, grid {q}.", q); cost("square, town given", h + f"QTH {t2}, grid {q}.", q); cost("square, no callsign", f"Good evening, my grid is {q}.", q); cost("town", h + f"name is Pat, QTH {t2}.", t2)
    print("bits for a station it has never seen: " + ", ".join(f"{n} {sum(v) / len(v):.1f}" for n, v in B.items()))
    for k, d in R.items(): print(f"{k:24}{rate([x for v in d.values() for x in v]):5.2f}   " + " ".join(f"{s} {rate(v):.2f}" for s, v in d.items() if s))
    print(f"every message decoded back exactly; {time.time() - t:.0f} s"); json.dump(R, open("ours.json", "w"))
