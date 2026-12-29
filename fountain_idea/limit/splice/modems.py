"""Factories for limit/bench.py: --modem splice.modems:t35 and so on. tNN: 8 phases until about N.N s, then 2 phases."""
from splice import cpms


def make(size, *plan, **k): return cpms.Cpm(size, 40., plan=plan, **k)


def whole(size): return make(size, ("8hs2", None))           # must equal 8hs2-patient, trial by trial
def two(size): return make(size, ("2rc3", None))             # must equal calc.two:two_rc
def t15(size): return make(size, ("8hs2", 1.5), ("2rc3", None))
def t25(size): return make(size, ("8hs2", 2.5), ("2rc3", None))
def t35(size): return make(size, ("8hs2", 3.5), ("2rc3", None))
def t50(size): return make(size, ("8hs2", 5.), ("2rc3", None))
def t70(size): return make(size, ("8hs2", 7.), ("2rc3", None))



# 16 phases first: xAB_CD is 16 phases until A.B s, 8 until C.D s, then 2
def jj8(size): return make(size, ('8hs2', 3.5), ('8hs2', None))      # a join with nothing changing: what the join alone costs
def x06_25(size): return make(size, ("16hs2", .6), ("8hs2", 2.5), ("2rc3", None))
def x10_25(size): return make(size, ("16hs2", 1.), ("8hs2", 2.5), ("2rc3", None))
def x14_25(size): return make(size, ("16hs2", 1.4), ("8hs2", 2.5), ("2rc3", None))
def x10_35(size): return make(size, ("16hs2", 1.), ("8hs2", 3.5), ("2rc3", None))


def built(name, _={}): return _.setdefault(name, globals()[name](128)) if name not in _ else _[name]


def x14_35(size): return make(size, ("16hs2", 1.4), ("8hs2", 3.5), ("2rc3", None))
def xjj2(size): return make(size, ("2rc3", 3.5), ("2rc3", None))      # the same for 2 phases (compare with two)
