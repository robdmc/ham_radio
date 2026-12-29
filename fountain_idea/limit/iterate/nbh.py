"""Round 6: the 64-valued code's loop (limit/nonbin/modem.py loop_nb, snapshot in nsnap/) with its two scalings as settings and a probe of claims against truth.
  inmul   : the power chosen for the search's likelihoods (the one that makes the checks most likely, 0.3..1 in tenths) is multiplied by this (1: as built)
  ingrid  : the powers offered (as built 0.3 .. 1.0 in tenths)
  back    : power on what goes back to the search, (weak-signal loop, plain loop); as built (0.8, 1.0)
  sched   : back power multiplied by this to the power of the pass number (1: no drift)
  bweak, bplain : the back power pass by pass (first pass first, the last value repeats) in the weak-signal loop / the plain loop; insched: the same for a multiplier on the
            power chosen for the likelihoods
probe (set .truth = true unit values before a try): one row per pass in .rows: pass, scale chosen, and for the likelihoods going INTO the code and the priors coming BACK
(per sent unit of 6 bits, in bit per bit): what they claim, what they hold, and the power that would make them hold most.
bench: --modem iterate.nbh:NAME"""
import os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
for p in (HERE, os.path.join(os.path.dirname(os.path.dirname(HERE)), "explore")):
    if p not in sys.path: sys.path.insert(0, p)
from nsnap import modem as nm, nb as nbc
from fsnap.stream import loud
from gmsk import crc24

POW = np.array([.3, .4, .5, .6, .7, .8, .9, 1., 1.15, 1.3, 1.5, 1.75, 2., 2.5])


def soft(L): w = np.exp(L - L.max(1, keepdims=True)); return w / w.sum(1, keepdims=True)
def claims(L): w = soft(L); return float(np.mean(6 + np.sum(w * np.log2(w + 1e-300), 1))) / 6
def holds(L, u): w = soft(L); return float(np.mean(6 + np.log2(w[np.arange(len(u)), u] + 1e-300))) / 6
def best(L, u): h = [holds(a * L, u) for a in POW]; return float(POW[int(np.argmax(h))]), max(h)


class Nbh(nm.Modem):
    def __init__(self, *a, inmul=1., ingrid=None, back=(.8, 1.), sched=1., bweak=None, bplain=None, insched=None, **k):
        super().__init__(*a, **k); self.inmul, self.ingrid, self.back, self.sched, self.truth, self.rows = inmul, nm.SCALES if ingrid is None else np.asarray(ingrid), back, sched, None, []
        self.bweak, self.bplain, self.insched = bweak, bplain, insched      # per-pass schedules (the last value repeats): power on what goes back in the weak-signal loop / in the plain loop; multiplier on the power chosen for the likelihoods

    def loop_nb(self, y, n, begun=None, may=True):
        """limit/nonbin/modem.py loop_nb with the settings above and the probe; otherwise line for line."""
        code = self.nb; raw, P, prior, Q, state, self.heard = begun or self.begin(y, n); P, prior = P.copy(), prior.copy(); k, q = code.k, code.q; self.trace = h = []; weak = False; most = self.passes; lay = []; T = 0
        for p, g, d, u0 in self.units:
            m = int(np.searchsorted(d, n)) // g
            if m: lay.append((p, g, d[:m * g], m, (np.arange(p.M)[None, :] + self.off[d[:m * g], None]) % p.M)); T += m
        lasts = sum(int((~self.known[s]).sum()) / p.rate for p, s, _ in self.heard_parts(n)); sym, r = self.sym[:T], self.mulr[:T]; c2v = np.full((code.M * code.dc, q), 1. / q)
        look = lambda: raw - loud(raw - self.heard, self.R) if self.notch else raw; self.rows = []; tr = None if self.truth is None else self.truth[:T]

        def info(l): w = np.exp(l - l.max(1, keepdims=True)); w /= w.sum(1, keepdims=True); return float(np.sum(6 + np.sum(w * np.log2(w + 1e-300), 1)))

        def heard():
            out = []
            for p, g, d, m, roll in lay:
                M = p.M; le = np.log(Q[d, :M] + 1e-30)[np.arange(m * g)[:, None], roll].reshape(m, g, M); ll = np.zeros((m,) + (M,) * g)
                for j in range(g): ll = ll + le[:, j].reshape((m,) + (1,) * j + (M,) + (1,) * (g - 1 - j))
                out.append(ll.reshape(m, q))
            ll = np.concatenate(out); tot = code.gather(ll, T); s = 1.; self.rawll = ll
            if self.honest: s = float(self.ingrid[np.argmax([nbc.check_ll(tot, code.cv, code.ch, code.mul, a) for a in self.ingrid])]) * self.inmul * (1. if self.insched is None else self.insched[min(len(h), len(self.insched) - 1)]); ll = ll * s; tot = tot * s
            return ll, tot, info(ll), s

        while len(h) < most:
            if h: Q, state = self.listen(look(), P, prior, state)
            ll, tot, said, s = heard()
            if not h: self.faint = said / lasts < self.weak
            if not h and self.faint and may:
                weak, most = True, max(most, self.weak_passes)
                for _ in range(4): e = Q ** .5 * prior; Q, state = self.listen(look(), e / e.sum(1, keepdims=True), prior, state)
                ll, tot, said, s = heard()
            hard, it, ok = code.decode(tot, self.rounds, c2v); post = tot + np.log(c2v[code.ve[:, 0]]) + np.log(c2v[code.ve[:, 1]]); h.append((said / k, info(post[code.info]) / k, s))
            bk = (self.back[0] if weak else self.back[1]) * self.sched ** (len(h) - 1); sc = self.bweak if weak else self.bplain
            if sc is not None: bk = sc[min(len(h) - 1, len(sc) - 1)]
            if tr is not None:
                one = np.log(nbc.spread(post, ll, sym, r, code.mul, 1.)); bi, bb = best(self.rawll, tr), best(one, tr)
                self.rows.append((len(h), s, claims(ll), holds(ll, tr), bi[0], bi[1], claims(bk * one), holds(bk * one, tr), bb[0], bb[1], float(weak), bk))
            if ok:
                b = np.packbits(code.message(hard)).tobytes()
                if int.from_bytes(b[-3:], "big") == crc24(b[:-3]): return b[:-3]
            if self.rule != "off":
                c = len(h); b1, b3, b5 = self.bars
                if h[0][0] < b1 or c == 3 and h[2][0] < b3 or c == 5 and h[4][0] < b5: return None
                if self.still and weak and c >= 5 and c > self.still[1] and h[-1][1] < .85 and max(h[-1][0] - h[-1 - self.still[1]][0], h[-1][1] - h[-1 - self.still[1]][1]) < self.still[0]: return None
            pg = nbc.spread(post, ll, sym, r, code.mul, bk); at = 0
            for p, g, d, m, roll in lay:
                M = p.M; x = pg[at:at + m].reshape((m,) + (M,) * g); at += m; marg = np.stack([x.sum(tuple(a for a in range(1, g + 1) if a != j + 1)) for j in range(g)], 1).reshape(m * g, M)
                pri = np.empty_like(marg); pri[np.arange(m * g)[:, None], roll] = marg; pri /= pri.sum(1, keepdims=True); prior[d, :M] = pri; both = pri * Q[d, :M] + 1e-30; P[d, :M] = pri if weak else both / both.sum(1, keepdims=True)
        return None

    def units_of(self, body):
        """The true value of every sent unit, in the order sent."""
        u = np.unpackbits(np.frombuffer(body + crc24(body).to_bytes(3, "big"), np.uint8)).astype(np.int64); return self.nb.mul[self.mulr, self.nb.encode(u)[self.sym]]


def make(**k): return lambda size: Nbh(size, 40., **{**nm.NB, **nm.RULED, "plan": (("8hs2", None),), **k})


nb = make()                                                  # must equal nonbin.modem:nb

FINE = np.arange(.3, 1.001, .05)
BW, BP = (1., .85, .85, .7, .7, .6), (1., .9, .9, .85, .85, .85, .85, .7)
v1 = make(bweak=BW, bplain=BP)                               # what goes back follows the measured best power, pass by pass
v2 = make(bweak=BW, bplain=BP, ingrid=FINE, insched=(1., 1., 1., .85))      # and the likelihoods: finer choice of power, x 0.85 from the fourth pass
v3 = make(bweak=(1., .8))                                    # only the first pass of the weak-signal loop undamped
v4 = make(ingrid=FINE)                                       # only the finer choice of power for the likelihoods
v5 = make(bweak=BW)                                          # the weak-signal loop's schedule alone: the plain loop (strong signal) is as built
