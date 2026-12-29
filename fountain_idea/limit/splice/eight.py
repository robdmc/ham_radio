"""8 phases throughout (limit/final's receiver, unfiltered, 267 symbols/s) with the known-symbol layouts: oOO_EE = opening, spacing. For bench.py."""
from splice import pilots


def _make(size, o, e): return pilots.build(size, (e, 5), (e, 5), o, on=pilots.base.WEAK_END, plan=(("8hs2", None),))
def o20_40(size): return _make(size, 20, 40)
def o10_40(size): return _make(size, 10, 40)
def o10_60(size): return _make(size, 10, 60)
