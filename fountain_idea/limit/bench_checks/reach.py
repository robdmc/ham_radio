"""Does echo reach limit 8hs2 on real paths? Today's receiver fits copies within +-2.5 ms; here +-5 ms, the outer ones subtracted using the decoder's beliefs.
  uv run --with numba --with numpy --with scipy python limit/bench.py --modem bench_checks.reach:wide --channel measured --snr=-6,0 --trials 40 --seed0 2000"""
import numpy as np


def wide(size):
    import cpm
    cpm.TAPS, cpm.NEAR = np.arange(-4, 5), slice(2, 7)       # read as globals by cpm.listen
    return cpm.Cpm(size, 40., kind="8hs2", padding=False)
