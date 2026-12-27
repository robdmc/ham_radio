# /// script
# requires-python = ">=3.9"
# dependencies = []
# ///
"""The compressor again in plain Python, nothing to install, sharing no code with pred.py. Slow, but it is the exact rule book: a version in any other language is right when it gives the same bytes on fixed.json (see check.py).

  uv run plain.py "CQ CQ DE K1ABC"
"""
import sys, array, re, os
M64 = 2**64 - 1; KINDS = 14; PLACES = 2**18
def mix(a, b):
    x = ((a ^ (b + 0x9E3779B97F4A7C15 & M64)) * 0xBF58476D1CE4E5B9) & M64; x ^= x >> 29; x = x * 0x94D049BB133111EB & M64; return x ^ (x >> 32)
def small(c): return c + 32 if 65 <= c <= 90 else c
def inword(c): return 97 <= small(c) <= 122 or 48 <= c <= 57
def kind(c): return 1 if 65 <= c <= 90 else 2 if 97 <= c <= 122 else 3 if 48 <= c <= 57 else 4 if c == 32 else 5 if c == 10 else 6 if c <= 1 else 7
def caller(t, who):
    """if a callsign has just ended, its prefix and number (that says where the station is); otherwise what it was. Nothing carries over from the last message."""
    if len(t) < 1 or t[-1] <= 1: return 0
    if inword(t[-1]) or len(t) < 5: return who
    w = []
    for c in reversed(t[:-1]):
        if not inword(c) or len(w) == 9: break
        w.insert(0, small(c))
    m = re.fullmatch(rb"([a-z]{1,2}|[0-9][a-z]|[a-z][0-9])([0-9])[a-z]{1,4}", bytes(w))
    if not m or len(w) < 4 or len(w) > 7: return who
    h = 9
    for c in m[1] + m[2]: h = mix(h, c)
    return h
def before(t, who):
    """14 fingerprints of the text so far (at most the last 60 letters)"""
    F = [mix(0, 1000)]; h = 0; shape = 7
    for k in range(1, 9):
        c = small(t[-k]) if len(t) >= k else 0; h = mix(h, c + 1)
        if k <= 6: F.append(mix(h, 1000 + k)); shape = mix(shape, 97 if 97 <= c <= 122 else 48 if 48 <= c <= 57 else c)
    F.append(mix(h, 1008)); w = []; j = len(t) - 1
    for _ in range(3):
        g = 5
        while j >= 0 and (inword(t[j]) or t[j] == 39): g = mix(g, small(t[j])); j -= 1
        w.append(g)
        while j >= 0 and not inword(t[j]): j = -1 if t[j] <= 1 else j - 1
    a, b, c = w; return F + [mix(a, 2000), mix(mix(a, b), 2001), mix(mix(mix(a, b), c), 2002), mix(mix(a, c), 2003), mix(shape, 2004), mix(mix(mix(a, b), who), 2006)]
def capital(t, l, F):
    """14 fingerprints for: is letter l a capital?"""
    a, b, c = [kind(t[-k]) if len(t) >= k else 6 for k in (1, 2, 3)]; r = n = 0
    for d in range(1, min(39, len(t)) + 1):
        if n == 6: break
        q = kind(t[-d])
        if q <= 2: r = r * 2 + (q == 1); n += 1
    r += 1 << n; s = l * 8 + a; ab = a * 8 + b
    v = [a, ab, a * 64 + b * 8 + c, mix(r, a), mix(r, ab), mix(l, ab), mix(F[8], s), mix(F[9], s), mix(F[10], s), mix(F[3], l), mix(F[5], l), mix(r & 7, ab), mix(r, l), mix(F[13], s)]
    return [mix(x, 3000 + k) for k, x in enumerate(v)]
def ints(kind, raw):
    a = array.array(kind); a.frombytes(raw)
    if sys.byteorder == "big": a.byteswap()
    return a
class Plain:
    def __init__(s, file=None):
        raw = open(file or os.path.join(os.path.dirname(os.path.abspath(__file__)), "model.bin"), "rb").read(); o = 0; P = []
        for kind_, n, size in (("i", 256, 4), ("i", 1538, 4), ("i", 64, 4), ("B", 64, 1), ("i", 24 * 28 * 16, 4), ("i", 129 * 28 * 16, 4), ("H", 2**23, 2)): P.append(ints(kind_, raw[o:o + n * size])); o += n * size
        s.LN, s.SQ, s.XS, s.BS, s.W1, s.W2, s.CELL = P; s.name = [array.array("H", bytes(2 * PLACES)) for _ in range(KINDS)]; s.seen = [[bytearray(PLACES), bytearray(PLACES)] for _ in range(KINDS)]; s.past = [0]; s.lock = False; s.who = 0
    def chance(s, u):
        u = min(49151, max(-49152, u)) + 49152; i, f = u >> 6, u & 63; return (s.SQ[i] * (64 - f) + s.SQ[i + 1] * f + 32) >> 6
    def trained(s, h):
        b = 4 * ((h >> 1) % 2**21)
        for e in s.CELL[b:b + 4]:
            if e >> 6 == h >> 54 and e & 63: return e & 63
        return 0
    def place(s, k, h):
        """where this contact's counts for h are, or None"""
        j = h % PLACES; q = h >> 48 | 1; N = s.name[k]; return j if N[j] == q else j ^ 1 if N[j ^ 1] == q else None
    def count(s, k, h, y):
        j = s.place(k, h); N = s.name[k]; S = s.seen[k]
        if j is None:
            j = h % PLACES; m = j ^ 1; total = lambda i: S[0][i] + S[1][i]
            if N[m] == 0 or (N[j] and total(m) < total(j)): j = m
            if N[j] and total(j) > 1 and h >> 40 & 3: return
            N[j] = h >> 48 | 1; S[0][j] = S[1][j] = 0
        p, n = S[y][j], S[1 - y][j]
        if p == 255: p, n = 128, (n + 1) // 2
        if n > 1: n = (n + 2) // 2
        S[y][j] = p + 1; S[1 - y][j] = n
    def bit(s, G, node, caps, choose, lr=262):
        """guess, let choose(chance of a 1) settle the bit, learn from it"""
        G = G if s.who else G[:13]; E = [s.trained(h) for h in G]; top = max([k for k in range(8) if E[k]], default=0); ev = [(s.XS[e], s.BS[e]) for e in E]
        for k, h in enumerate(G):
            j = s.place(k, h)
            if j is None: ev.append((0, 0)); continue
            a, z = s.seen[k][0][j], s.seen[k][1][j]; ev.append((s.LN[z] - s.LN[a], sum(a + z > m for m in (1, 2, 4, 8, 16, 48, 150)) + 8 * (a > 0 and z > 0)))
        n = len(G); r1 = (top + 8 * (1 if caps else 2 if n == 14 and E[13] else 0)) * 448; r2 = (128 if caps else node) * 448; at = [((k if k < n else k - n + 14) * 16 + b, x) for k, (x, b) in enumerate(ev)]
        u = sum(s.W1[r1 + i] * x for i, x in at) >> 20; v = sum(s.W2[r2 + i] * x for i, x in at) >> 20; y = choose(min(65535, max(1, s.chance((u + v) >> 1))))
        e = ((y << 16) - s.chance(u)) * lr; f = ((y << 16) - s.chance(v)) * lr
        for i, x in at: s.W1[r1 + i] += (e * x + 2**23) >> 24; s.W2[r2 + i] += (f * x + 2**23) >> 24
        for k, h in enumerate(G): s.count(k, h, y)
        return y
    def letter(s, choose, lr=262):
        """one letter, bit by bit. choose(chance, bits so far) returns the next bit"""
        t = s.past[-60:]; s.who = caller(t, s.who); F = before(t, s.who); node = 1
        for _ in range(7): node = node * 2 + s.bit([mix(h, node) for h in F], node, 0, lambda p: choose(p, node), lr)
        l = node - 128
        if not s.lock and 97 <= l <= 122: l -= 32 * s.bit(capital(t, l, F), 0, 1, lambda p: choose(p, node), lr)
        s.lock = l in (2, 3) or (s.lock and l != 0); s.past.append(l); return l
    def send(s, text, lr=262):
        out = bytearray(); lo, hi = 0, 2**32 - 1
        if sum(c.isalpha() for c in text) >= 8 and (text == text.upper() or text == text.lower()): text = ("\2" if text == text.upper() else "\3") + text.lower()      # one mark for all capitals or none
        for c in text.encode("ascii") + b"\0":
            def choose(p, node):
                nonlocal lo, hi
                y = int(c < 97) if node >= 128 else (small(c) + 128 >> 7 - node.bit_length()) & 1; mid = lo + (hi - lo) // 65536 * p
                if y: hi = mid
                else: lo = mid + 1
                while lo >> 24 == hi >> 24: out.append(hi >> 24); lo = lo << 8 & 0xFFFFFFFF; hi = hi << 8 & 0xFFFFFFFF | 255
                return y
            s.letter(choose, lr)
        for m in range(5):
            k = 32 - 8 * m; e = (lo + 2**k - 1) >> k << k
            if lo <= e <= hi: out += e.to_bytes(5, "big")[1:1 + m]; break
        return bytes(out).rstrip(b"\0")
    def take(s, code):
        lo, hi, pos = 0, 2**32 - 1, 4; got = int.from_bytes(code[:4].ljust(4, b"\0"), "big"); out = bytearray()
        def choose(p, node):
            nonlocal lo, hi, pos, got
            mid = lo + (hi - lo) // 65536 * p; y = int(got <= mid)
            if y: hi = mid
            else: lo = mid + 1
            while lo >> 24 == hi >> 24: lo = lo << 8 & 0xFFFFFFFF; hi = hi << 8 & 0xFFFFFFFF | 255; got = got << 8 & 0xFFFFFFFF | (code[pos] if pos < len(code) else 0); pos += 1
            return y
        while True:
            l = s.letter(choose)
            if l == 0: t = out.decode("ascii"); return t[1:].upper() if t[:1] == "\2" else t[1:] if t[:1] == "\3" else t
            out.append(l)
if __name__ == "__main__":
    m = " ".join(sys.argv[1:]); c = Plain().send(m); print(f"{len(m)} letters -> {len(c)} bytes: {c.hex()}"); assert Plain().take(c) == m
