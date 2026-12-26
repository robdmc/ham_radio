# /// script
# requires-python = ">=3.11"
# dependencies = ["numpy", "scipy", "numba"]
# ///
"""Compare VARA HF levels with stock DATAC3 and DATAC4 on real band recordings.

  uv run explore/compare.py RECORDING.wav [...] [--snrs -6,-3,0,3,6,10,15,20] [--each 4] [--levels 500]

Every mode is added, one frame at a time, at the same places, times and fading (two paths 2 ms apart, 1 Hz) in each
recording, then decoded with the place known to about 5 Hz and 5 ms. So this measures decoding, not finding.
SNR is average signal power in 3 kHz against the band's median noise, as in datac.py. VARA is decoded by our own
receiver (vara.py), which may be weaker than the real program's.
"""
import argparse, json
from concurrent.futures import ProcessPoolExecutor
import numpy as np, scipy.fft as sf
from scipy.signal import resample_poly
import datac, vara


def trial(x, fs, wave, f, t, snr, seed, decode):
    """One faded frame in its own copy of the band. decode(slice, start in it) -> True if the frame came back."""
    w = resample_poly(np.pad(datac.fade(wave, np.random.default_rng(seed)), (0, 80)), fs // 8000, 1); n = len(w)
    i, pad = int(t * fs), int(.5 * fs); y = x[i - pad:i + n + pad].copy()
    seg = x[i:i + n // fs * fs].reshape(-1, fs // 100); noise = np.median(abs(sf.fft(seg, axis=1)) ** 2) / np.log(2) / seg.shape[1] ** 2 * 30
    y[pad:pad + n] += (np.sqrt(noise * 10 ** (snr / 10)) * w * np.exp(2j * np.pi * (f * np.arange(n) / fs % 1))).astype(np.complex64)
    return decode(y)


def one_recording(job):
    path, names, snrs, each, seed = job
    x, fs, _, _ = datac.load(path); rng = np.random.default_rng(seed); out = []
    places = [(rng.uniform(-.44, .44) * fs, rng.uniform(1, len(x) / fs - 8), rng.uniform(-5, 5), rng.uniform(-.005, .005), int(rng.integers(1 << 31))) for _ in range(each)]
    lv = {l.name: l for bw in vara.LAYOUT for l in vara.levels(bw)}
    for name in names:
        for f, t, df, dt, s in places:
            if name in lv:
                l = lv[name]; body = rng.bytes(l.bytes - 2); wave = resample_poly(vara.modulate(l, body), 2, 3)
                lead = {"Fsk": 0, "Psk": 16 / 3000, "Ofdm": 8 / 3000}[l.kind] + .001       # to the first sample of interest, mid-path
                def dec(y):
                    r = vara.decode(y, fs, l, f + df, .5 + lead + dt); return bool(r) and r[0] == body
            else:
                m = datac.Mode(name); body = rng.bytes(m.bytes - 2); wave = m.packet(body)
                dec = lambda y: m.decode(datac.cut(y, fs, f + df, .5 + dt, m)) == body
            for snr in snrs: out.append((name, snr, trial(x, fs, wave, f, t, snr, s, dec)))
    return path, out


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("recordings", nargs="+"); p.add_argument("--snrs", default="-6,-3,0,3,6,10,15,20"); p.add_argument("--each", type=int, default=4)
    p.add_argument("--levels", default="500"); p.add_argument("--jobs", type=int, default=4); p.add_argument("--out")
    a = p.parse_args(); snrs = [float(v) for v in a.snrs.split(",")]
    lv = [l for bw in vara.LAYOUT for l in vara.levels(bw) if str(bw) in a.levels.split(",") or l.name in a.levels.split(",")]
    names = ["DATAC4", "DATAC3"] + [l.name for l in lv]
    with ProcessPoolExecutor(a.jobs) as pool: res = list(pool.map(one_recording, [(r, names, snrs, a.each, k) for k, r in enumerate(a.recordings)]))
    if a.out: json.dump(res, open(a.out, "w"), default=str)
    n = a.each * len(a.recordings)
    print(f"{n} frames per cell, {len(a.recordings)} recordings. Percent decoded; then best-case useful bit/s at each SNR (share decoded x bytes / airtime)")
    print(f"{'mode':8}{'kind':>5}{'bytes':>6}{'sec':>5}{'peak dB':>8} |" + "".join(f"{s:>5g}" for s in snrs) + " |" + "".join(f"{s:>6g}" for s in snrs))
    for name in names:
        if name.startswith("DATAC"): m = datac.Mode(name); kind, size, secs, w = "Codec", m.bytes - 2, m.n / 8000, m.packet(bytes(m.bytes - 2))
        else: l = next(l for l in lv if l.name == name); kind, size, secs, w = l.kind, l.bytes - 3, l.seconds, vara.modulate(l, np.random.default_rng(0).bytes(l.bytes - 2))
        peak = 10 * np.log10((abs(w) ** 2).max() / np.mean(abs(w) ** 2))
        ok = [np.mean([r[2] for _, o in res for r in o if r[0] == name and r[1] == s]) for s in snrs]
        print(f"{name:8}{kind:>5}{size:>6}{secs:>5.1f}{peak:>8.1f} |" + "".join(f"{100 * v:>5.0f}" for v in ok) + " |" + "".join(f"{v * size * 8 / secs:>6.0f}" for v in ok))


if __name__ == "__main__":
    main()
