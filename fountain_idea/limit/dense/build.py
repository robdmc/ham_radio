"""Make limit/dense/cpmf.py from explore/cpm.py: the same receiver, plus an optional transmit filter per kind that the receiver KNOWS.
Four changes, all listed in CHANGES.md:
  1. FILTERS: kind -> symmetric low-pass taps at 8 kHz (empty for a kind = that kind exactly as in explore/cpm.py);
  2. wave(): the sent samples pass the filter (no delay);
  3. table(): the receiver's table of what each history looks like holds the FILTERED samples, so the path fit keeps its five copies
     for the channel instead of spending them on the filter;
  4. listen(): a sample's power is no longer taken to be 1 (the filtered signal ripples); it is worked out from the table (rippled()).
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
# 4. the receiver took every sample's power to be 1 when judging how unsure it is of the signal; with a filter the power ripples, so it is worked out
b = s[s.index('@nb.njit(cache=True, fastmath=True)\ndef believed('):s.index('def moved(')]
p = b.replace('def believed(P, X, L, spr):', 'def rippled(P, X, L, spr):').replace('"""Average signal given independent phase probabilities P: samples in each symbol\'s interval."""', '"""limit/dense: average POWER of the signal given independent phase probabilities P, sample by sample (believed, with powers for samples and no turning)."""')
assert p.count('acc[j] += W[i] * X[i, EDGE + j]') == 1 and p.count('z = np.exp(2j * np.pi * r / M)') == 1
p = p.replace('acc[j] += W[i] * X[i, EDGE + j]', 'acc[j] += W[i] * (X[i, EDGE + j].real ** 2 + X[i, EDGE + j].imag ** 2)').replace('z = np.exp(2j * np.pi * r / M)', 'z = 1.')
swap('def moved(', p + 'def moved(')
swap('var = np.maximum(0, 1 - abs(s[:N]) ** 2)', 'var = np.maximum(0, (np.r_[rippled(P, X, self.L, self.spr).real, np.ones(N)][:N] if self.kind in FILTERS else 1) - abs(s[:N]) ** 2)')
s = s.replace('"""Constant-power modem', '"""[limit/dense/cpmf.py: explore/cpm.py with a transmit filter the receiver knows; made by build.py, see CHANGES.md]\nConstant-power modem', 1)
(pathlib.Path(__file__).parent / "cpmf.py").write_text(s); print("wrote cpmf.py,", len(s.splitlines()), "lines")
