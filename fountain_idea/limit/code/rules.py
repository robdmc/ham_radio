"""Give-up rules for lowcode.Cpm(rule=...). A rule sees what every pass so far reported, (hx, hf, scale) each: bits heard and bits believed, as shares of the
message, and how far the soft bits were scaled down. True: give the try up."""


def old(h):
    """Today's thrifty rule and the older one at the third pass (gmsk.py, cpm.py)."""
    n = len(h); hx, hf, sc = zip(*h)
    if n == 3 and hx[-1] < .8: return True
    enough = hx[0] >= .75 and sc[0] >= .35; return not (enough and (n < 3 or hf[-1] >= .85 or hf[-1] - min(hf[-3:]) >= .05 and hf[-1] >= max(hf) or hx[-1] - hx[-3] >= .05))


def third(h):
    """Thrifty off: only the older rule."""
    return len(h) == 3 and h[-1][0] < .8


def make(first, need, gain, look=2, high=.85):
    """first: least hx at the first pass; need: least hx at the third; gain: least rise of hf over the last `look` passes, in shares of the message."""
    def rule(h):
        n = len(h); hx, hf, _ = zip(*h)
        if hx[0] < first or n >= 3 and hx[-1] < need: return True
        return n > look and hf[-1] < high and hf[-1] - hf[-1 - look] < gain
    return rule


def steps(a, b, gain, look):
    """a: least hx at the third pass; b: least at the fifth; and give up when over `look` passes neither hx nor hf rose by `gain` and the message is not nearly there."""
    def rule(h):
        n = len(h)
        if n == 3 and h[2][0] < a or n == 5 and h[4][0] < b: return True
        return n >= 5 and n > look and h[-1][1] < .85 and max(h[-1][0] - h[-1 - look][0], h[-1][1] - h[-1 - look][1]) < gain
    return rule


def ladder(first, a, b, gain, look):
    """steps, with a floor under the first look too, set below anything seen on a try that worked: it only spares hopeless early tries the next two passes."""
    rest = steps(a, b, gain, look); return lambda h: h[0][0] < first or rest(h)


new = ladder(.45, .85, 1., .04, 3)                           # the one recommended; numbers in limit/TRIALS.md
weak = ladder(.4, .8, .9, .02, 4)                            # looser, for the weak-signal loop (lowcode.Cpm(weakfix=.33)), whose beliefs climb more slowly
