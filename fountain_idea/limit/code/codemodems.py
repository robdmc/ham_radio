"""Modems for limit/bench.py: PYTHONPATH=limit/code ... python limit/bench.py --modem codemodems:ladder ..."""
import lowcode as lc, rules


def ladder(size): return lc.Cpm(size, 40., rule=rules.new)                                  # today's code, 5% steps, 10 passes, new give-up rule
def patient(size): return lc.Cpm(size, 40., rule=rules.third)                               # the same without the rule (bench.py's 8hs2-patient)
def eager(size): return lc.Cpm(size, 40., rule=rules.new, step=1.025, loops=16)             # new rule, tries twice as often, up to 16 passes
def nimble(size): return lc.Cpm(size, 40., rule=rules.new, loops=16, skip=4.)                 # new rule, 5% steps, up to 16 passes, hopeless tries passed over
def quick(size): return lc.Cpm(size, 40., rule=rules.new, step=1.025, loops=16, skip=4.)    # the same with 2.5% steps
def today(size): return lc.Cpm(size, 40., rule=rules.old)                                   # must equal bench.py's 8hs2
def joined(size): return lc.Cpm(size, 40., variant="g11", rule=rules.weak, loops=16, skip=4., weakfix=.33)      # everything: the weak-signal loop of limit/iterate, real parity below 1/5, new rule, skipping
def joined5(size): return lc.Cpm(size, 40., variant="now", rule=rules.weak, loops=16, skip=4., weakfix=.33)     # the same with repeats, as today
def joined7(size): return lc.Cpm(size, 40., variant="g7", rule=rules.weak, loops=16, skip=4., weakfix=.33)      # joined with one new generator only, octal 11 (rate 1/7)
def joined25(size): return lc.Cpm(size, 40., variant="g11", rule=rules.weak, loops=16, skip=4., weakfix=.25)    # joined, going over to the weak-signal loop only under .25 claimed bit
