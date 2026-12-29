"""Receiver variants for the shared benchmark (limit/bench.py --modem iterate.fixed:NAME). All are today's signal and code; only the receiver's loop
(and, where named, the spacing of the known runs) differs. Built on probe.Probe, a subclass of explore/cpm.py:Cpm.
  auto     weak signal (first soft bits claim under 0.33 bit each): 4 more path refinements before the first decode, then up to 20 passes in which the
           path and noise are refitted from what the decoder says of each symbol from elsewhere only, and what is fed back is scaled by 0.8.
           Strong signal: the loop as built. Give-up rule off.
  auto60 / auto80 / auto120   the same with a run of 5 known symbols every 60 / 80 / 120 symbols instead of 40 (8.5% / 6.4% / 4.3% known, against 12.7%)
  patient80                   the as-built loop, give-up rule off, known runs every 80: separates the two effects
  auto25   RECOMMENDED: as auto with the switch at 0.25 bit. Keeps the weak-signal gain and, unlike auto, costs nothing on fading paths at -6 dB.
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import probe


def make(size, **k): return probe.Probe(size, 40., kind="8hs2", padding=False, **k)


WEAK = dict(thrifty=False, auto=.33, pfit=0., damp=.8, loops=20, more=4)


def auto(size): return make(size, **WEAK)


def auto60(size): return make(size, every=60, **WEAK)


def auto80(size): return make(size, every=80, **WEAK)


def auto120(size): return make(size, every=120, **WEAK)


def patient80(size): return make(size, thrifty=False, every=80)


def auto25(size): return make(size, **{**WEAK, "auto": .25})      # the switch set lower: weak-signal loop only when the first soft bits claim under 0.25 bit each
