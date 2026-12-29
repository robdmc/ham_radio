"""Factories for limit/bench.py: the receiver as built (explore/cpm.py, untouched) with thinner alphabets added at run time.
  uv run --with numba --with numpy --with scipy python limit/bench.py --modem calc.two:two --channel awgn --snr=-15 --trials 6 --jobs 1"""


def _make(size, name, spec, **k):
    import cpm; cpm.KINDS[name] = spec(cpm.KINDS["8hs2"][3]); return cpm.Cpm(size, 40., kind=name, padding=False, **k)


def two(size): return _make(size, "2hs20", lambda hs: (2, 20, 10, hs, 2), thrifty=False, alike=(0, 1, 1, 0, 1))          # 2 phases, half sine x2, 400 symbols/s, receiver at 800 Hz


def two_fine(size): return _make(size, "2hs20f", lambda hs: (2, 20, 5, hs, 2), thrifty=False, alike=(0, 1, 1, 0, 1))      # the same, receiver at 1600 Hz


def two_thrifty(size): return _make(size, "2hs20", lambda hs: (2, 20, 10, hs, 2), alike=(0, 1, 1, 0, 1))


def four(size): return _make(size, "4hs28", lambda hs: (4, 28, 7, hs, 2), thrifty=False)           # 4 phases at 285.7 symbols/s (507 Hz: 1% over)


def _rc3(t):
    import numpy as np; return np.where(abs(t) < 1.5, 1 + np.cos(2 * np.pi * t / 3), 0)


def two_rc(size):                                            # 2 phases, raised cosine over 3 symbols, 400 symbols/s: 481 Hz by density, 403 Hz by total power
    import cpm; cpm.KINDS["2rc3"] = (2, 20, 10, _rc3, 3); return cpm.Cpm(size, 40., kind="2rc3", padding=False, thrifty=False, alike=(0, 1, 1, 0, 1))


def _rc5(t):
    import numpy as np; return np.where(abs(t) < 2.5, 1 + np.cos(2 * np.pi * t / 5), 0)


def two_rc5(size):                                           # 2 phases, raised cosine over 5 symbols, 16 samples a symbol (500 symbols/s)
    import cpm; cpm.KINDS["2rc5"] = (2, 16, 8, _rc5, 5); return cpm.Cpm(size, 40., kind="2rc5", padding=False, thrifty=False, alike=(0, 1, 1, 0, 1))


def two_rc5_17(size):                                        # the same at 17 samples a symbol (470.6 symbols/s), receiver at 470.6 Hz x 1
    import cpm; cpm.KINDS["2rc5s"] = (2, 17, 17, _rc5, 5); return cpm.Cpm(size, 40., kind="2rc5s", padding=False, thrifty=False, alike=(0, 1, 1, 0, 1))


def two_rc5_18(size):                                        # the same at 18 samples a symbol (444.4 symbols/s): safely inside 500 Hz
    import cpm; cpm.KINDS["2rc5w"] = (2, 18, 9, _rc5, 5); return cpm.Cpm(size, 40., kind="2rc5w", padding=False, thrifty=False, alike=(0, 1, 1, 0, 1))
