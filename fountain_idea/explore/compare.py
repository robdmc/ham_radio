# /// script
# requires-python = ">=3.11"
# dependencies = ["numpy", "scipy", "numba"]
# ///
"""Compare VARA HF levels and Data2G 1.0 modes with stock DATAC3 and DATAC4 on real band recordings.

  uv run explore/compare.py RECORDING.wav [...] [--snrs -6,-3,0,3,6,10,15,20] [--each 4] [--levels 500] [--modes DATAC3,500/6,n10-qpsk-r1/3]

Every mode is added, one frame at a time, at the same places, times and fading (two paths 2 ms apart, 1 Hz) in each
recording, then decoded with the place known to about 5 Hz and 5 ms. So this measures decoding, not finding.
SNR is average signal power in 3 kHz against the band's median noise, as in datac.py. VARA is decoded by our own
receiver (vara.py), which may be weaker than the real program's. DATAC and Data2G are decoded by their own receivers,
which must also find the packet's opening and read its header; VARA here is handed its mode and place.
A Data2G burst carries separately checked codewords, so it can arrive in part: "decoded" means all of it, and bit/s
counts the parts that arrived. Its airtime includes everything it sends: front, preamble, header and, in the tone modes, the
control codeword (not counted as data). Run setup.sh first.
"""
import argparse, json, sys
from concurrent.futures import ProcessPoolExecutor
from functools import partial
from pathlib import Path
import numpy as np, scipy.fft as sf
from scipy.signal import hilbert, resample_poly
import datac, vara

sys.path.insert(0, str(Path(__file__).parent / "vendor/data2g-1.0"))      # ahead of explore/data2g.py, which has the same name
from data2g import audio, codes, receiver
from data2g.arq import burst as d2b, modes as d2m, phy

DATA2G = [f"n10-{m}" for m in ("qpsk-r1/5", "qpsk-r1/3", "qpsk-r1/2", "16qam-r1/3", "qpsk-r3/4", "16qam-r1/2", "16qam-r2/3",
          "16qam-r3/4", "64l-r3/4", "256l-r3/4")] + ["fsk8r50-r1/3", "fsk8r50-r1/2", "fsk16r25-r1/3", "fsk16r25-r1/2"]


def data2g_burst(name, rng):
    """Two codewords, as sent on the air at the 500 Hz cap: (complex baseband at 8 kHz, the burst, data bytes)."""
    spec = d2m.MODES[name]; tones = d2m.is_cpm(spec); body = lambda s: rng.bytes(codes.payload_bytes(s))
    first = d2b.Slot(d2b.ctl_mask(0, 0, 5), 0, body(d2m.ctl_spec(spec))) if tones else d2b.Slot(d2b.data_mask(0, 0, 5), 0, body(spec))
    b = d2b.TxBurst(name, [first, d2b.Slot(d2b.data_mask(0, 1, 5), 0, body(spec))], 0)
    a = phy.full_scale(phy.tx_audio(b), b); z = hilbert(a) * np.exp(-2j * np.pi * 1500 * np.arange(len(a)) / 8000)
    return z / np.sqrt(np.mean(abs(z) ** 2)), b, codes.payload_bytes(spec) * (1 if tones else 2)


def data2g_decode(b, fs, f, y, half=340):
    """Share of the burst's data codewords that came back, from Data2G's own receiver on audio centred on 1500 Hz."""
    n = len(y) // (fs // 100) * (fs // 100); X = sf.fft(y[:n]); m = n * 8000 // fs; h = half * n // fs; k = np.arange(-h, h + 1)
    Y = np.zeros(m, complex); Y[k + round(1500 * n / fs)] = X[(k + round(f * n / fs)) % n]
    a = sf.ifft(Y).real; a = audio.Blanker()(a * .05 / a.std())       # its live receiver removes clicks first
    try: r = receiver.receive_any(a, lead=8000)
    except Exception: return 0.0                # a header read past the audio: a miss, as in Data2G's own studies
    if r is None or r["spec"].name != b.submode or r["n_cw"] != len(b.slots): return 0.0
    rx = phy.ModemRx(r, {})
    return float(np.mean([rx.decode(i, s.mask_id, 0, None) == s.payload for i, s in enumerate(b.slots) if s.mask_id[2] < 128]))


def trial(x, fs, wave, f, t, snr, seed, decode):
    """One faded frame in its own copy of the band. decode(slice, start in it) -> True (or the share) if the frame came back."""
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
            elif name in d2m.MODES:
                wave, b, _ = data2g_burst(name, rng); dec = partial(data2g_decode, b, fs, f + df)
                t = min(t, len(x) / fs - len(wave) / 8000 - 1)          # the tone modes outlast the 8 s kept free
            else:
                m = datac.Mode(name); body = rng.bytes(m.bytes - 2); wave = m.packet(body)
                dec = lambda y: m.decode(datac.cut(y, fs, f + df, .5 + dt, m)) == body
            for snr in snrs: out.append((name, snr, trial(x, fs, wave, f, t, snr, s, dec)))
    return path, out


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("recordings", nargs="+"); p.add_argument("--snrs", default="-6,-3,0,3,6,10,15,20"); p.add_argument("--each", type=int, default=4)
    p.add_argument("--levels", default="500"); p.add_argument("--jobs", type=int, default=4); p.add_argument("--out")
    p.add_argument("--modes", help="exactly these, instead of DATAC3, DATAC4, --levels and all 500 Hz Data2G modes")
    a = p.parse_args(); snrs = [float(v) for v in a.snrs.split(",")]
    lv = [l for bw in vara.LAYOUT for l in vara.levels(bw) if str(bw) in a.levels.split(",") or l.name in a.levels.split(",")]
    names = ["DATAC4", "DATAC3"] + [l.name for l in lv] + DATA2G
    if a.modes: names = a.modes.split(","); lv = [l for bw in vara.LAYOUT for l in vara.levels(bw) if l.name in names]
    with ProcessPoolExecutor(a.jobs) as pool: res = list(pool.map(one_recording, [(r, names, snrs, a.each, k) for k, r in enumerate(a.recordings)]))
    if a.out: json.dump(res, open(a.out, "w"), default=str)
    n = a.each * len(a.recordings)
    print(f"{n} frames per cell, {len(a.recordings)} recordings. Percent decoded; then best-case useful bit/s at each SNR (share decoded x bytes / airtime)")
    print(f"{'mode':15}{'kind':>5}{'bytes':>6}{'sec':>5}{'peak dB':>8} |" + "".join(f"{s:>5g}" for s in snrs) + " |" + "".join(f"{s:>6g}" for s in snrs))
    for name in names:
        if name.startswith("DATAC"): m = datac.Mode(name); kind, size, secs, w = "Codec", m.bytes - 2, m.n / 8000, m.packet(bytes(m.bytes - 2))
        elif name in d2m.MODES: w, _, size = data2g_burst(name, np.random.default_rng(0)); kind, secs = "D2G", len(w) / 8000
        else: l = next(l for l in lv if l.name == name); kind, size, secs, w = l.kind, l.bytes - 3, l.seconds, vara.modulate(l, np.random.default_rng(0).bytes(l.bytes - 2))
        peak = 10 * np.log10((abs(w) ** 2).max() / np.mean(abs(w) ** 2))
        got = [[r[2] for _, o in res for r in o if r[0] == name and r[1] == s] for s in snrs]
        ok, part = [np.mean([v == 1 for v in g]) for g in got], [np.mean(g) for g in got]
        print(f"{name:15}{kind:>5}{size:>6}{secs:>5.1f}{peak:>8.1f} |" + "".join(f"{100 * v:>5.0f}" for v in ok) + " |" + "".join(f"{v * size * 8 / secs:>6.0f}" for v in part))


if __name__ == "__main__":
    main()
