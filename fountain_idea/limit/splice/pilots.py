"""The integrator's modem with the known symbols laid out part by part. Factories for limit/bench.py, by name:
b60r5_w40r5_o20 = a run of 5 every 60 symbols in the parts before the 2 phases, a run of 5 every 40 in the 2 phases, an opening of 20. today = b40r5_w40r5_o20.
A leading a40r5_ lays out the first 0.6 s (8 phases) apart from the 4 phases that follow.
modem_0152.py is limit/final/modem.py as it stood at 01:52, when `final` became the three-part stream."""
import functools, re
import numpy as np
from splice import modem_0152 as base
from final import stream
from final.stream import FS, ALIKE, REACH, Part, area, believed, crc24, spliced, table


def runs(n, first, gap, run, rng):
    """Known or not, and where the runs end: as the original draws them."""
    known = np.zeros(n, bool); known[:first] = True; k = first; ends = [k]
    while k < n: k += gap - run + int(rng.integers(-gap // 4, gap // 4 + 1)); known[k:k + run] = True; k += run; ends.append(k)
    return known, ends


class Laid(stream.Cpm):
    """stream.Cpm with its own (every, run) per part. Every part ends where it ends today, whatever the layout; 5 known symbols stay on each side of a join."""
    def __init__(self, size=128, longest=40., plan=(("8hs2", None),), layout=None, opening=20, notch=True, honest=.5, thrifty=False, padding=False):
        super().__init__(size, longest, plan, notch=notch, honest=honest)      # today's layout: gives the parts, their ends, and the try times
        layout = layout or [(40, 5)] * len(plan)
        self.sent_today = np.concatenate([[0], np.cumsum(self.bits_each())]); self.known_today = self.known
        if opening == 20 and all(tuple(q) == (40, 5) for q in layout): self.sent = self.sent_today; return
        K, V, F = [], [], []
        for i, (p, (gap, run)) in enumerate(zip(self.parts, layout)):
            rng = np.random.default_rng(5 + i); last = i + 1 == len(self.parts); first = opening if i == 0 else 5; known, ends = runs(p.n, first, gap, run, rng); v = rng.integers(0, p.M, p.n)
            stops = [(0, first)] + [(e - run, e) for e in ends[1:] if e <= (p.n if last else p.n - max(gap // 2, 5 + run))]
            if not last: stops.append((p.n - 5, p.n))
            known[:] = False
            for a, b in stops: known[a:b] = True; v[a:b] = np.resize(ALIKE[p.M], b - a)
            K.append(known); V.append(v); F.append(rng.integers(0, 2, (int((~known).sum()), p.b)).ravel())
        self.known, self.v, self.flip = np.concatenate(K), np.concatenate(V), np.concatenate(F); self.sent = np.concatenate([[0], np.cumsum(self.bits_each())])
        # the turns and the joins, as stream.Cpm.__init__ works them out
        p = self.parts[0]; x = spliced(self.parts, V)[self.dec // 2:self.total:self.dec]; j = self.dec // 2 + self.dec * np.arange(len(x)); x = x * np.exp(1j * p.twist * j); E = np.eye(self.wide)[self.v]; self.turn = np.ones(len(x), complex); one = None
        for q in self.parts:
            m = slice(q.m0, q.m0 + q.n * q.spr); turn = np.exp(1j * (p.twist - q.twist) * j[m]); s = believed(E[q.k0:q.k0 + q.n, :q.M], table(q.kind), q.L, q.spr) * turn; c = np.vdot(s[q.L * q.spr:], x[m][q.L * q.spr:]); c /= abs(c); one = one or c; self.turn[m] = turn * c / one
        self.join = {q.m0: x[q.m0:q.m0 + q.L * q.spr] / one for q in self.parts[1:]}

    def bits_each(self): return np.concatenate([np.where(self.known[p.k0:p.k0 + p.n], 0, p.b) for p in self.parts])


class Pilots(base.Modem, Laid):
    def tries(self):
        """Each try falls when as many coded bits have arrived as at today's try of the same number, so a thinner layout tries sooner and a denser one later."""
        if self.sent is self.sent_today: yield from super().tries(); return
        for t in super().tries():
            bits = self.sent_today[self.count(t)]
            if bits > self.sent[-1]: return
            yield self.when(max(1, int(np.searchsorted(self.sent, bits)))) / FS


def build(size, body=(40, 5), weak=(40, 5), opening=20, start=None, on=base.ALL, plan=None):
    k = dict(rule="off")
    for s in on: k.update(base.SWITCHES[s])
    if plan: k["plan"] = plan
    if len(k["plan"]) == 1: weak, start = body, body
    return Pilots(size, 40., layout=[start or body] + [body] * (len(k["plan"]) - 2) + [weak] * (len(k["plan"]) > 1), opening=opening, **k)


def today(size): return build(size)
def best(size): return build(size, (60, 5), (60, 5), 10)      # = b60r5_w60r5_o10


def __getattr__(name):
    m = re.fullmatch(r"(?:a(\d+)r(\d+)_)?b(\d+)r(\d+)_w(\d+)r(\d+)_o(\d+)", name)
    if not m: raise AttributeError(name)
    s, a = m.groups()[:2], list(map(int, m.groups()[2:])); start = (int(s[0]), int(s[1])) if s[0] else None; return lambda size: build(size, tuple(a[:2]), tuple(a[2:4]), a[4], start)


def native(size):
    """The same layout by the arguments stream.Cpm already has, nothing else: the parts then end on the nearest known run and the tries keep their 5% steps from an earlier first one."""
    k = dict(rule="off")
    for s in base.ALL: k.update(base.SWITCHES[s])
    return base.Modem(size, 40., every=(60,), opening=10, **k)
