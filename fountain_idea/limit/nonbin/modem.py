"""The combined modem: every adopted change behind a named switch. python limit/bench.py --modem final.modem:final ...

SWITCHES names the changes, ALL the ones in `final`. Factories: plain (none: equals bench's 8hs2), patient (rule off: equals 8hs2-patient), final (all of ALL),
final_weak (the same with the stream plan for the weak end), one per switch
(rule, passes, skip, dense, weak, parity, splice, opening: that change alone on `patient`), and no_<switch> (final_weak without it).
stream.py and turbo.py are snapshots of the tracks' work (README.md says whose).
"""
import sys
from pathlib import Path
import numpy as np
for p in (Path(__file__).resolve().parents[1], Path(__file__).resolve().parents[2] / "explore"):
    if str(p) not in sys.path: sys.path.insert(0, str(p))
from final import stream, turbo
from nonbin import nb as nbc                                 # NONBIN: the code over 64-valued symbols
import json, os
from scipy.signal import firwin
from gmsk import crc24, known_bits
from final.stream import FS, loud

# ---------------------------------------------------------------- when to give a try up. h: one (heard, believed, scale) per pass so far, the first two in shares of the message


def as_built(h):
    """explore/cpm.py, thrifty=True."""
    n = len(h); hx, hf, sc = zip(*h)
    if n == 3 and hx[-1] < .8: return True
    enough = hx[0] >= .75 and sc[0] >= .35; return not (enough and (n < 3 or hf[-1] >= .85 or hf[-1] - min(hf[-3:]) >= .05 and hf[-1] >= max(hf) or hx[-1] - hx[-3] >= .05))


def off(h):
    """explore/cpm.py, thrifty=False."""
    return len(h) == 3 and h[-1][0] < .8


def ladder(first, third, fifth, gain, look):
    """Least share heard at passes 1, 3 and 5; from pass 5 also: something must have risen by `gain` over the last `look` passes, unless the message is nearly there."""
    def rule(h):
        n = len(h)
        if h[0][0] < first or n == 3 and h[2][0] < third or n == 5 and h[4][0] < fifth: return True
        return n >= 5 and n > look and h[-1][1] < .85 and max(h[-1][0] - h[-1 - look][0], h[-1][1] - h[-1 - look][1]) < gain
    return rule


STRONG, WEAK = ladder(.4, .8, .9, -9, 2), ladder(.4, .8, .9, .02, 4)      # for the loop as built (never stopped for standstill); for the weak-signal loop


def half_sine(t): return np.where(abs(t) < 1, np.cos(np.pi * t / 2), 0)


# limit/dense: 8 and 4 phases at 363.6 symbols/s through a 2-symbol low-pass at the sender (the receiver takes it for an echo); and the 2 phases at the same symbol rate, so that one receiver rate (727 Hz) serves both
stream.KINDS["8hs22"] = (8, 22, 11, half_sine, 2); stream.KINDS["4hs22"] = (4, 22, 11, half_sine, 2); stream.KINDS["4hs30"] = (4, 30, 10, stream.KINDS["8hs2"][3], 2); stream.KINDS["2rc3s"] = (2, 22, 11, stream.KINDS["2rc3"][3], 3); stream.ALIKE[4] = (0, 3, 1, 1, 1)
FILTERED, FILTER = ("8hs22", "4hs22"), firwin(45, .4 * 8000 / 22, fs=8000)


class Modem(stream.Cpm):
    """rule: as_built, off or ladder; passes: most per try; skip: pass over tries that what was heard, growing as time ^ skip, cannot make, two at most (0: none); step: ratio between tries;
    weak: the weak-signal loop when the first soft bits claim less than this many bits per second of data (200 is 0.25 for each bit of the 8-phase signal; 0: never);
    twice: a weak try runs the loop as built first and the weak-signal loop after it, and reads if either does (limit/iterate/both.py); parity: a name from turbo.VARIANTS; plan: alphabets and the seconds at which each ends."""
    def __init__(self, size=128, longest=40., rule="as_built", passes=10, skip=0., step=1.05, weak=0., parity="now", plan=(("8hs2", None),), twice=False, code="turbo", base=37, rounds=8, weak_passes=20, bars=(.4, .8, .9), still=(.02, 4), cheap=False, plain=(.02, 6, .7), weak_bars=None, **k):
        super().__init__(size, longest, plan=plan, **k); self.rule, self.passes, self.skip, self.step, self.weak, self.twice = rule, passes, skip, step, weak, twice; self.code = turbo.Code(8 * size + 24, len(self.flip), parity)
        self.cheap, self.plain, self.weak_bars, self.lastweak = cheap, plain, weak_bars, False      # NONBIN, round 3. cheap: standstill judged by new highs, in the plain loop too (plain: gain, passes, belief under which it applies), and 8 decoder
                                                             # rounds a pass once every code symbol is out; weak_bars: the bars inside the weak-signal loop, where a try that will read climbs fast (None: as bars)
        self.weak_passes, self.bars, self.still, self.nb = weak_passes, bars, still, None      # NONBIN: weak_passes: most passes in the weak-signal loop (20 as built); bars: least share heard at passes 1, 3, 5; still: in the weak-signal loop only, (gain, over how many passes) or None
        if code == "nb":                                     # NONBIN: code="nb": the 64-valued code in place of the turbo code. base: symbols on a check of the coarsest graph; rounds: of the decoder a pass
            self.nb = nbc.Code(8 * size + 24, 6, base=base); self.rounds = rounds; self.units = []; u0 = 0; self.off = np.random.default_rng(11).integers(0, 8, len(self.known))      # off: a known turn of every data symbol
            for i, p in enumerate(self.parts):               # a unit (6 bits) = 6 / b consecutive data symbols of ONE part; the 0 to 5 data symbols left over before a join are sent as known symbols
                assert 6 % p.b == 0; g = 6 // p.b; d = p.k0 + np.flatnonzero(~self.known[p.k0:p.k0 + p.n]); U = len(d) // g
                if i + 1 < len(self.parts): self.known[d[U * g:]] = True
                self.units.append((p, g, d[:U * g], u0)); u0 += U
            self.sym, self.mulr = self.nb.stream(u0)

        kinds = [p.kind for p in self.parts]; self.filtered = next((i for i, q in enumerate(kinds) if q not in FILTERED), len(kinds))      # leading parts that pass the filter
        if self.filtered:                                    # their level: the highest peak over long random runs meets the constant-power part's
            rng = np.random.default_rng(1); self.level = 1 / max(abs(np.convolve(stream.wave(q, rng.integers(0, stream.KINDS[q][0], 60000)), FILTER, "same")).max() for q in sorted(set(kinds[:self.filtered])))

    def symbols(self, body):
        if self.nb is None: return super().symbols(body)
        u = np.unpackbits(np.frombuffer(body + crc24(body).to_bytes(3, "big"), np.uint8)).astype(np.int64); c = self.nb.mul[self.mulr, self.nb.encode(u)[self.sym]]; v = self.v.copy()
        for p, g, d, u0 in self.units: dig = (c[u0:u0 + len(d) // g, None] // p.M ** np.arange(g - 1, -1, -1)) % p.M; v[d] = (dig.ravel() + self.off[d]) % p.M      # top digit first, each then turned
        return v

    def send(self, body):
        x = super().send(body)
        if not self.filtered: return x
        f = np.convolve(x, FILTER, "same") * self.level
        if self.filtered == len(self.parts): return f
        end = self.parts[self.filtered].at; m = np.clip((end + 22 - np.arange(len(x))) / 44, 0, 1); m = m * m * (3 - 2 * m); return f * m + x * (1 - m)      # hand over within two known symbols

    def tries(self):
        t = self.first
        while t < self.seconds: yield self.when(self.count(t)) / FS; t *= self.step
        yield self.seconds

    def receive(self, y, since=0.):
        y = self.front(y); wait = 0.
        for t in self.tries():
            if t <= since or t < wait: continue
            end = int((.25 + t + .014) * FS) - 120
            if end + 120 > len(y): return None
            r = self.attempt(y[:end], self.count(t)); h = self.trace
            if os.environ.get("NB_TRACE"): open(os.environ["NB_TRACE"], "a").write(json.dumps(dict(t=t, ok=bool(r), weak=bool(self.faint), h=[[round(float(v), 4) for v in e] for e in h])) + "\n")
            if r: return r, t
            bb = self.weak_bars if self.lastweak and self.weak_bars else self.bars; bar = {1: .4, 3: .8} if self.nb is None else {1: bb[0], 3: bb[1]}
            if self.skip and len(h) <= 3: wait = t * max(1, bar.get(len(h), 0) / max(h[-1][0], .02)) ** (1 / self.skip) * .999; wait = min(wait, t * 1.12)      # never far: now and then one try hears next to nothing by bad luck

    def attempt(self, y, n, begun=None):
        if not self.twice: return self.loop(y, n, begun)
        begun = begun or self.begin(y, n); r = self.loop(y, n, begun, False)
        if r or not self.faint: return r
        return self.loop(y, n, begun)

    def loop(self, y, n, begun=None, may=True):
        """One run of the pass loop. may: the weak-signal loop is allowed."""
        if self.nb is not None: return self.loop_nb(y, n, begun, may)
        code = self.code; raw, P, prior, Q, state, self.heard = begun or self.begin(y, n); P, prior = P.copy(), prior.copy(); k = code.k; ext = None; self.trace = h = []; weak = False; most = self.passes; scale = 1.
        parts = [(p, int((~self.known[s]).sum())) for p, s, _ in self.heard_parts(n)]; d = sum(p.b * m for p, m in parts); lasts = sum(m / p.rate for p, m in parts); slot = code.order[:d]; sign = 1 - 2 * self.flip[:d]; before = np.zeros(d)
        count = lambda x: np.bincount(slot, x, code.N); look = lambda: raw - loud(raw - self.heard, self.R) if self.notch else raw      # take out only what our own signal does not explain

        def soft(scale):
            x = np.clip(self.bits(Q, prior) * sign - before, -40, 40)
            if self.honest:
                for _ in range(2): scale = float(np.clip(scale * max(self.honesty(count(x * scale)), .05) ** self.honest, .3, 1))
                x = x * scale
            return x, scale

        while len(h) < most:
            if h: Q, state = self.listen(look(), P, prior, state)
            x, scale = soft(scale)
            if not h: self.faint = known_bits(x) / lasts < self.weak
            if not h and self.faint and may:   # limit/iterate: refine the path further, then refit it only from what others say of each symbol, and feed back less
                weak, most = True, max(most, self.weak_passes)
                for _ in range(4): g = Q ** .5 * prior; Q, state = self.listen(look(), g / g.sum(1, keepdims=True), prior, state)
                x, scale = soft(scale)
            full, ext = code.soft(count(x), ext, 3); b = np.packbits(full[:k] < 0).tobytes(); h.append((known_bits(x) / k, known_bits(full[:k]) / k, scale))
            if int.from_bytes(b[-3:], "big") == crc24(b[:-3]): return b[:-3]
            if {"as_built": as_built, "off": off, "ladder": WEAK if weak else STRONG}[self.rule](h): return None
            now = np.clip(full[slot], -30, 30); before = np.clip(now - x, -30, 30) * (.8 if weak else 1.); self.phases(before * sign, prior); self.phases(before * sign if weak else now * sign, P)
        return None


    def loop_nb(self, y, n, begun=None, may=True):
        """NONBIN. The pass loop with the 64-valued code. The search is used as it is (likelihoods and priors of single symbols): a unit's likelihood is the product over its
        symbols, the code's answer goes back as each symbol's marginal; no soft bit is formed. trace: (information the scaled likelihoods claim, information in the code's
        beliefs of the message symbols, the scale), the first two in shares of the message, as for the turbo code."""
        code = self.nb; raw, P, prior, Q, state, self.heard = begun or self.begin(y, n); P, prior = P.copy(), prior.copy(); k, q = code.k, code.q; self.trace = h = []; weak = False; most = self.passes; lay = []; T = 0
        for p, g, d, u0 in self.units:                       # the units wholly heard: the first T of the stream
            m = int(np.searchsorted(d, n)) // g
            if m: lay.append((p, g, d[:m * g], m, (np.arange(p.M)[None, :] + self.off[d[:m * g], None]) % p.M)); T += m
        lasts = sum(int((~self.known[s]).sum()) / p.rate for p, s, _ in self.heard_parts(n)); sym, r = self.sym[:T], self.mulr[:T]; c2v = np.full((code.M * code.dc, q), 1. / q)
        look = lambda: raw - loud(raw - self.heard, self.R) if self.notch else raw

        def info(l): w = np.exp(l - l.max(1, keepdims=True)); w /= w.sum(1, keepdims=True); return float(np.sum(6 + np.sum(w * np.log2(w + 1e-300), 1)))      # bits

        def heard():
            out = []
            for p, g, d, m, roll in lay:
                M = p.M; le = np.log(Q[d, :M] + 1e-30)[np.arange(m * g)[:, None], roll].reshape(m, g, M); ll = np.zeros((m,) + (M,) * g)
                for j in range(g): ll = ll + le[:, j].reshape((m,) + (1,) * j + (M,) + (1,) * (g - 1 - j))
                out.append(ll.reshape(m, q))
            ll = np.concatenate(out); tot = code.gather(ll, T); s = 1.
            if self.honest: s = float(SCALES[np.argmax([nbc.check_ll(tot, code.cv, code.ch, code.mul, a) for a in SCALES])]); ll = ll * s; tot = tot * s      # the power that makes the checks most likely
            return ll, tot, info(ll), s

        while len(h) < most:
            if h: Q, state = self.listen(look(), P, prior, state)
            ll, tot, said, s = heard()
            if not h: self.faint = said / lasts < self.weak
            if not h and self.faint and may:
                weak, most = True, max(most, self.weak_passes)
                for _ in range(4): e = Q ** .5 * prior; Q, state = self.listen(look(), e / e.sum(1, keepdims=True), prior, state)
                ll, tot, said, s = heard()
            hard, it, ok = code.decode(tot, 8 if self.cheap and T >= code.N else self.rounds, c2v); post = tot + np.log(c2v[code.ve[:, 0]]) + np.log(c2v[code.ve[:, 1]]); h.append((said / k, info(post[code.info]) / k, s))
            if ok:
                b = np.packbits(code.message(hard)).tobytes()
                if int.from_bytes(b[-3:], "big") == crc24(b[:-3]): return b[:-3]
            if self.rule != "off":                           # the ladder, with this code's own bars
                c = len(h); b1, b3, b5 = self.weak_bars if weak and self.weak_bars else self.bars; self.lastweak = weak
                if h[0][0] < b1 or c == 3 and h[2][0] < b3 or c == 5 and h[4][0] < b5: return None
                if self.cheap:                               # round 3: no new high (by `gain`) in what is heard or believed within the last `look` passes, while the belief is under the ceiling
                    st = (*self.still, .85) if weak else self.plain
                    if st and c >= 5 and c > st[1]:
                        a = np.array(h); L = int(st[1])
                        if a[-L:, 1].max() < st[2] and a[-L:, 0].max() - a[:-L, 0].max() < st[0] and a[-L:, 1].max() - a[:-L, 1].max() < st[0]: return None
                elif self.still and weak and c >= 5 and c > self.still[1] and h[-1][1] < .85 and max(h[-1][0] - h[-1 - self.still[1]][0], h[-1][1] - h[-1 - self.still[1]][1]) < self.still[0]: return None
            pg = nbc.spread(post, ll, sym, r, code.mul, .8 if weak else 1.); at = 0
            for p, g, d, m, roll in lay:
                M = p.M; x = pg[at:at + m].reshape((m,) + (M,) * g); at += m; marg = np.stack([x.sum(tuple(a for a in range(1, g + 1) if a != j + 1)) for j in range(g)], 1).reshape(m * g, M)
                pri = np.empty_like(marg); pri[np.arange(m * g)[:, None], roll] = marg; pri /= pri.sum(1, keepdims=True); prior[d, :M] = pri; both = pri * Q[d, :M] + 1e-30; P[d, :M] = pri if weak else both / both.sum(1, keepdims=True)
        return None


SCALES = np.arange(.3, 1.01, .1)

# ---------------------------------------------------------------- factories

SWITCHES = {"rule": dict(rule="ladder"), "passes": dict(passes=16), "skip": dict(skip=4.), "dense": dict(step=1.025), "weak": dict(weak=200.), "parity": dict(parity="g11"), "twice": dict(twice=True), "splice": dict(plan=(("8hs2", 4.5), ("2rc3", None))), "opening": dict(plan=(("8hs22", .6), ("4hs22", 4.5), ("2rc3s", None)))}
BASE = ("rule", "passes", "skip", "weak", "parity"); ALL = (*BASE, "opening"); WEAK_END = (*BASE, "splice")      # opening and splice are two plans for the stream: the last named counts


def build(size, *on):
    k = dict(rule="off")
    for s in on: k.update(SWITCHES[s])
    return Modem(size, 40., **k)


def plain(size): return Modem(size, 40.)
def patient(size): return build(size)
def final(size): return build(size, *ALL)
def final_weak(size): return build(size, *WEAK_END)          # the plan for the weak end: today's 8 phases to 4.5 s, then 2
def final35(size): return Modem(size, 40., **{**dict(rule="ladder", passes=16, skip=4., weak=200., parity="g11"), "plan": (("8hs2", 3.5), ("2rc3", None))})      # the turn to 2 phases a second earlier, as the splice track has it
def four(size, until=4.5): return Modem(size, 40., rule="ladder", passes=16, skip=4., weak=200., parity="g11", plan=(("4hs22", until), ("2rc3s", None)))      # 4 phases, filtered, in place of the 8
def four27(size): return four(size, 2.7)
def final_twice(size): return build(size, *WEAK_END, "twice")
def mid(size, a=2.7, b=4.5, **k): return Modem(size, 40., **{**dict(rule="ladder", passes=16, skip=4., weak=200., parity="g11", plan=(("8hs2", a), ("4hs30", b), ("2rc3", None))), **k})      # 4 phases at 267 symbols/s between the 8 and the 2
def mid65(size): return mid(size, 2.7, 6.5)
def four35(size): return four(size, 3.5)
def four25(size): return four(size, 2.5)
def four99(size): return Modem(size, 40., rule="off", plan=(("4hs22", None),))      # equals dense.modems:g22p4
def final_dense(size): return build(size, *WEAK_END, "dense")


def rule(size): return build(size, "rule")
def passes(size): return build(size, "passes")
def skip(size): return build(size, "rule", "skip")            # needs the rule: it reads which bar the try failed at
def dense(size): return build(size, "dense")
def weak(size): return build(size, "weak")
def parity(size): return build(size, "parity")
def splice(size): return build(size, "splice")
def opening(size): return build(size, "opening")
def splice35(size): return Modem(size, 40., rule="off", plan=(("8hs2", 3.5), ("2rc3", None)))      # equals splice.modems:t35


# final_weak without one change
def no_rule(size): return build(size, *(s for s in WEAK_END if s not in ("rule", "skip")))
def no_weak(size): return build(size, *(s for s in WEAK_END if s != "weak"))
def no_parity(size): return build(size, *(s for s in WEAK_END if s != "parity"))
def no_splice(size): return build(size, *(s for s in WEAK_END if s != "splice"))


# ---------------------------------------------------------------- NONBIN: the 64-valued code
NB = dict(code="nb", passes=24, weak_passes=40, weak=200., rounds=24)


def nbm(size, plan=(("8hs2", None),), **k): return Modem(size, 40., **{**NB, "rule": "off", "plan": plan, **k})
def nb_off(size): return nbm(size)                           # 8 phases throughout, never gives a try up, no skipping
def nb_off12(size): return nbm(size, base=12)
def turbo40(size): return Modem(size, 40., rule="ladder", passes=16, skip=4., weak=200., parity="g11", weak_passes=40)      # the turbo code, 8 phases throughout, all receiver switches, 40 passes in the weak-signal loop
def final_weak40(size): return Modem(size, 40., rule="ladder", passes=16, skip=4., weak=200., parity="g11", weak_passes=40, plan=(("8hs2", 4.5), ("2rc3", None)))
def nb_r30(size): return nbm(size, rounds=30)                # tuning: 30 decoder rounds a pass
def nb_w400(size): return nbm(size, weak=400.)               # tuning: the weak-signal loop up to 400 bit/s claimed
def nb_w400r(size): return nbm(size, weak=400., rounds=30)


RULED = dict(rule="ladder", skip=4., bars=(.5, .65, .75), still=(.02, 6))      # this code's give-up rule: least share heard at passes 1, 3, 5; in the weak-signal loop, from pass 7 on, a gain of .02 over 6 passes; and the skipping
def nb_const(size): return nbm(size, **RULED)                                                        # 8 phases throughout: constant power
def nb_late(size): return nbm(size, plan=(("8hs2", 8.), ("2rc3", None)), **RULED)                    # 8 phases, the turn to 2 phases only at 8 s
def nb_open(size): return nbm(size, plan=(("8hs22", .6), ("4hs22", 4.5), ("2rc3s", None)), **RULED)  # the plan of `final` (filtered opening, 0.9 dB peak over mean), with this code
def nb_four(size): return nbm(size, plan=(("8hs22", .6), ("4hs22", None)), **RULED)                  # filtered throughout: 8 phases to 0.6 s, then 4 phases for good
def nb_r2(size): return nb_const(size)                        # as measured in round 2 (limit/nonbin/GRID.md)
CHEAP = dict(rule="ladder", skip=4., bars=(.5, .6, .7), still=(.02, 4), plain=(.02, 6, .7), cheap=True)      # round 3: safer bars, standstill in both loops, fewer decoder rounds at the weak end
def nb_cheap(size): return nbm(size, **CHEAP)
def nb_cheap2(size): return nbm(size, **CHEAP, weak_bars=(.5, .8, .9))      # and the turbo modem's bars at passes 3 and 5 inside the weak-signal loop
def nb(size): return nb_p5(size)                              # round 3 (defined below): same airtime as round 2 on 16 paired signals a cell, about half its work                           # the best plan found: 8 phases throughout (the filtered openings lose at -12 dB with this code; see limit/TRIALS.md)
def nb_p4(size): return nbm(size, **{**CHEAP, "plain": (.02, 4, .7)}, weak_bars=(.5, .8, .9))      # tuning: the plain loop's standstill over 4 passes instead of 6
def nb_p5(size): return nbm(size, **{**CHEAP, "plain": (.02, 5, .7)}, weak_bars=(.5, .8, .9))
