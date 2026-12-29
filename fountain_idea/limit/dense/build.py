"""Make limit/dense/cpmf.py from explore/cpm.py: the same receiver, plus an optional transmit filter per kind that the receiver KNOWS.
Three changes, all listed in CHANGES.md:
  1. FILTERS: kind -> symmetric low-pass taps at 8 kHz (empty for a kind = that kind exactly as in explore/cpm.py);
  2. wave(): the sent samples pass the filter (no delay);
  3. table(): the receiver's table of what each history looks like holds the FILTERED samples, so the path fit keeps its five copies
     for the channel instead of spending them on the filter.
Usage: uv run --with numpy python build.py"""
import pathlib
src = pathlib.Path(__file__).resolve().parents[2] / "explore" / "cpm.py"; s = src.read_text()


def swap(old, new):
    global s
    assert s.count(old) == 1, old[:70]; s = s.replace(old, new)


swap('TAPS = np.arange(-2, 3); NEAR = slice(0, 5)', 'FILTERS = {}                                                 # limit/dense: kind -> symmetric low-pass taps at 8 kHz applied to the sent samples and known to the receiver\nTAPS = np.arange(-2, 3); NEAR = slice(0, 5)')
swap('    return np.exp(1j * np.pi / M * np.cumsum(np.convolve(x, g)[:len(x)]))\n',
     '    w = np.exp(1j * np.pi / M * np.cumsum(np.convolve(x, g)[:len(x)])); return np.convolve(w, FILTERS[kind], "same") if kind in FILTERS else w      # limit/dense: the transmit filter\n')
swap('    return np.exp(1j * np.pi / M * (sum(a[L - 1 - j][:, None] * done(n + j * sps) for j in range(L)) + (M - 1) * n / sps))\n',
     '''    if kind in FILTERS:                                      # limit/dense: the same waveforms at every 8 kHz sample the filter reaches, filtered where tone 0 sits at 0 Hz, then thinned
        f = FILTERS[kind]; h = len(f) // 2; m = np.arange(-e - h, sps + e + h); full = np.exp(1j * np.pi / M * (sum(a[L - 1 - j][:, None] * done(m + j * sps) for j in range(L)) + (M - 1) * m / sps))
        twist = f * np.exp(1j * np.pi * (M - 1) / M * np.arange(-h, h + 1) / sps); return np.array([np.convolve(r, twist, "valid") for r in full])[:, n + e]
    return np.exp(1j * np.pi / M * (sum(a[L - 1 - j][:, None] * done(n + j * sps) for j in range(L)) + (M - 1) * n / sps))
''')
s = s.replace('"""Constant-power modem', '"""[limit/dense/cpmf.py: explore/cpm.py with a transmit filter the receiver knows; made by build.py, see CHANGES.md]\nConstant-power modem', 1)
(pathlib.Path(__file__).parent / "cpmf.py").write_text(s); print("wrote cpmf.py,", len(s.splitlines()), "lines")
