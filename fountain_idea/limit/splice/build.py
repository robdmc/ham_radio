"""One-off: makes splice/cpms.py from explore/cpm.py by exact text replacement, so CHANGES.md and the copy cannot drift apart."""
import pathlib
here = pathlib.Path(__file__).parent; t = (here.parent.parent / "explore" / "cpm.py").read_text()


def swap(old, new):
    global t; assert t.count(old) == 1, (t.count(old), old[:80]); t = t.replace(old, new)


# 1 kinds
swap('''TAPS = np.arange(-2, 3);''', '''KINDS["2rc3"] = (2, 20, 10, lambda t: np.where(abs(t) < 1.5, 1 + np.cos(2 * np.pi * t / 3), 0), 3)                                          # SPLICE: 2 phases, 400 symbols/s, 481 Hz
KINDS["16hs2"] = (16, 30, 10, KINDS["8hs2"][3], 2)            # SPLICE
ALIKE = {16: (0, 6, 2, 2, 2), 8: (0, 3, 1, 1, 1), 2: (0, 1, 1, 0, 1)}      # SPLICE: the known run in each alphabet
TAPS = np.arange(-2, 3);''')

# 2 the signal: several parts, one phase
swap('''@lru_cache
def table(kind):''', '''def spliced(parts, vs):
    """SPLICE. Parts one after another on one running phase. parts: Part objects; vs: phases of each. A part's phases count from the phase the one before ends on."""
    end = max(p.at + (len(v) + p.L) * p.sps for p, v in zip(parts, vs)); f = np.zeros(end + 1)
    for p, v in zip(parts, vs):
        a = 2 * ((v - np.r_[0, v[:-1]]) % p.M) - (p.M - 1); x = np.zeros(len(v) * p.sps); x[::p.sps] = a; g = np.convolve(x, np.diff(np.r_[0, area(p.kind)])) * np.pi / p.M; f[p.at:p.at + len(g)] += g
    return np.exp(1j * np.cumsum(f))


class Part:
    """SPLICE. A stretch of the stream in one alphabet. at: first audio sample; k0: index of its first symbol in the whole stream; n: symbols."""
    def __init__(self, kind, at, k0, n):
        self.kind, self.at, self.k0, self.n = kind, at, k0, n; self.M, self.sps, self.dec, _, self.L = KINDS[kind]; self.spr = self.sps // self.dec; self.b = self.M.bit_length() - 1; self.rate = FS / self.sps; self.m0 = at // self.dec
        gray = np.arange(self.M) ^ np.arange(self.M) >> 1; self.place = np.argsort(gray); self.bit = (gray[:, None] >> np.arange(self.b - 1, -1, -1)) & 1; self.twist = np.pi * (self.M - 1) / self.M / self.sps


@lru_cache
def table(kind):''')

i = t.index("class Cpm:"); head = t[:i]
(here / "cpms.py").write_text(head + (here / "body.py").read_text())
