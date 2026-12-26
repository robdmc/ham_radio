# /// script
# requires-python = ">=3.11"
# dependencies = ["numpy", "scipy", "numba"]
# ///
"""The test-bed: score our own modems (modems.py), VARA HF levels, Data2G 1.0 modes and stock DATAC on real band recordings.

  uv run explore/compare.py RECORDING.wav [...] [--snrs=-6,-3,0,3,6,10] [--each 4] [--modes mine,DATAC3,500/6,n10-qpsk-r1/3]
                                                 [--path measured,simulated-even] [--average-only]
  uv run explore/compare.py --check              the test-bed against known answers

Every mode is added, one frame at a time, at the same places, times and paths in each recording, then decoded with the place
known to about 5 Hz and 5 ms. So this measures decoding, not finding. SNR is signal power in 3 kHz against the band's median
noise. Each run is scored twice: at equal average power, and at equal peak power, where a signal is turned down until its
highest peak is at the stated SNR (no clipping, which real transmitters do allow a little). Each path is scored apart: trust a
winner only if it leads on both.
VARA is decoded by our own receiver (vara.py), which may be weaker than the real program's. DATAC and Data2G are decoded by
their own receivers, which must also find the packet's opening and read its header; VARA here is handed its mode and place.
A Data2G burst carries separately checked codewords, so it can arrive in part: "decoded" means all of it, and bit/s
counts the parts that arrived. Its airtime includes everything it sends: front, preamble, header and, in the tone modes, the
control codeword (not counted as data). An endless code's airtime is what it needed. Run setup.sh first.
"""
import argparse, importlib.util, json, sys, wave as wave_module
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache, partial
from pathlib import Path
import numpy as np, scipy.fft as sf
from scipy.signal import hilbert, resample_poly, welch
import datac, modems, paths, vara

sys.path.insert(0, str(Path(__file__).parent / "vendor/data2g-1.0"))      # ahead of explore/data2g.py, which has the same name
from data2g import audio, codes, receiver
from data2g.arq import burst as d2b, modes as d2m, phy

OWN = str(Path(__file__).parent / "modems.py")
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


def trial(x, fs, wave, f, t, snr, seed, decode, path="simulated"):
    """One faded frame in its own copy of the band. decode(slice, start in it) -> True (or the share) if the frame came back."""
    w = resample_poly(np.pad(paths.THROUGH[path](wave, np.random.default_rng(seed)), (0, 80)), fs // 8000, 1); n = len(w)
    i, pad = int(t * fs), int(.5 * fs); y = x[i - pad:i + n + pad].copy()
    seg = x[i:i + n // fs * fs].reshape(-1, fs // 100); noise = np.median(abs(sf.fft(seg, axis=1)) ** 2) / np.log(2) / seg.shape[1] ** 2 * 30
    y[pad:pad + n] += (np.sqrt(noise * 10 ** (snr / 10)) * w * np.exp(2j * np.pi * (f * np.arange(n) / fs % 1))).astype(np.complex64)
    return decode(y)


@lru_cache
def ours(file):
    """{name: modem} from a file laid out like modems.py."""
    spec = importlib.util.spec_from_file_location("modems_" + Path(file).stem, file); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    return {k: v() if callable(v) else v for k, v in {**m.MODEMS, **getattr(m, "CHECKS", {})}.items()}


def our_receive(m, body, fs, f, dt, y):
    """(share, airtime spent, wrong answer?). A claim to have needed less than the whole frame is tested on that much audio."""
    y = y[int((.5 - modems.LEAD + dt) * fs):]; n = len(y) // (fs // 100) * (fs // 100); k = n * 8000 // fs; X = sf.fft(y[:n]); q = np.arange(-k // 2, k // 2)
    Y = np.zeros(k, complex); Y[q % k] = X[(q + round(f * n / fs)) % n]; z = sf.ifft(Y) * 8000 / fs; r = m.receive(z)
    if r is None: return 0., m.seconds, False
    got, used = r if isinstance(r, tuple) else (r, m.seconds)
    if got == body and used < m.seconds:
        z = z[:int((modems.LEAD + used + .015) * 8000)]; again = m.receive(z)          # 15 ms: tuning in time and the path's delay
        if not again or again[0] != body: return 0., m.seconds, False
    return (1., used, False) if got == body else (0., m.seconds, True)


LEVELS = {l.name: l for bw in vara.LAYOUT for l in vara.levels(bw)}


def family(name, own): return "Ours" if name in own else "VARA" if name in LEVELS else "Data2G" if name in d2m.MODES else "Codec2"


def make(name, rng, own):
    """One random frame: (complex baseband at 8 kHz, useful bytes, seconds, receiver(fs, f, df, dt) -> function of the slice)."""
    if name in own:
        m = own[name]; body = rng.bytes(m.bytes); return m.send(body), m.bytes, m.seconds, lambda fs, f, df, dt: partial(our_receive, m, body, fs, f + df, dt)
    if name in LEVELS:
        l = LEVELS[name]; body = rng.bytes(l.bytes - 2); lead = {"Fsk": 0, "Psk": 16 / 3000, "Ofdm": 8 / 3000}[l.kind] + .001       # to the first sample of interest, mid-path
        def receiver(fs, f, df, dt):
            def dec(y): r = vara.decode(y, fs, l, f + df, .5 + lead + dt); return bool(r) and r[0] == body
            return dec
        return resample_poly(vara.modulate(l, body), 2, 3), l.bytes - 3, l.seconds, receiver
    if name in d2m.MODES:
        wave, b, size = data2g_burst(name, rng); return wave, size, len(wave) / 8000, lambda fs, f, df, dt: partial(data2g_decode, b, fs, f + df)
    m = datac.Mode(name); body = rng.bytes(m.bytes - 2)
    return m.packet(body), len(body), m.n / 8000, lambda fs, f, df, dt: lambda y: m.decode(datac.cut(y, fs, f + df, .5 + dt, m)) == body


def shape(name, own):
    """(useful bytes, seconds, peak over average dB, 99% power width Hz, width Hz outside which all is 26 dB below the inside's mean density)"""
    # the peak leaves out 5 ms at each end, where changing the sampling rate rings
    rng = np.random.default_rng(0); W = [make(name, rng, own) for _ in range(6)]; w = [v[0] / np.sqrt(np.mean(abs(v[0]) ** 2)) for v in W]
    peak = np.mean([10 * np.log10((abs(v[40:-40]) ** 2).max()) for v in w]); fr, P = welch(np.concatenate(w), 8000, "hann", 1024, return_onesided=False, detrend=False); o = np.argsort(abs(fr)); a, p = abs(fr[o]), P[o]
    c = np.cumsum(p); outside = np.maximum.accumulate(p[::-1])[::-1]; ok = np.flatnonzero(np.r_[outside[1:], 0] <= c / np.arange(1, len(p) + 1) * 10 ** -2.6)[0]
    return W[0][1], W[0][2], peak, 2 * a[np.searchsorted(c, .99 * c[-1])], 2 * a[ok]


def one_recording(job):
    rec, names, snrs, each, seed, path, own_file = job       # snrs: {mode: average SNRs}
    x, fs, _, _ = datac.load(rec); own = ours(own_file); rng = np.random.default_rng(seed); out = []
    places = [(rng.uniform(-.44, .44) * fs, rng.uniform(1, len(x) / fs - 8), rng.uniform(-5, 5), rng.uniform(-.005, .005), int(rng.integers(1 << 31))) for _ in range(each)]
    for name in names:
        for f, t, df, dt, s in places:
            wave, _, secs, receiver = make(name, rng, own); dec = receiver(fs, f, df, dt)
            if name in own: wave = wave / np.sqrt(np.mean(abs(wave) ** 2))
            t = max(1, min(t, len(x) / fs - len(wave) / 8000 - 1))          # some outlast the 8 s kept free
            for snr in snrs[name]:
                r = trial(x, fs, wave, f, t, snr, s, dec, path); out.append((name, snr, *(r if isinstance(r, tuple) else (float(r), secs, False))))
    return rec, path, out


def score(res, names, shapes, snrs):
    """Percent decoded and useful bit/s for each mode, then the best mode of each family at equal average and at equal peak power."""
    R = [{} for _ in res]                                    # per recording: (mode, SNR) -> [share, airtime, wrong, frames, whole frames]
    for d, (_, _, o) in zip(R, res):
        for n, s, v, secs, bad in o: e = d.setdefault((n, s), np.zeros(5)); e += v, secs, bad, 1, v == 1
    def rate(n, s, idx): e = sum(R[i][n, s] for i in idx); return e[0] * shapes[n][0] * 8 / e[1]
    every = range(len(R)); print(f"{'mode':15}{'family':>7}{'bytes':>6}{'sec':>5}{'peak dB':>8}{'99% Hz':>7}{'26 dB Hz':>9} |" + "".join(f"{s:>5g}" for s in snrs["show"]) + " |" + "".join(f"{s:>6g}" for s in snrs["show"]) + "   wrong")
    for n in names:
        z = shapes[n]; e = [sum(R[i][n, s] for i in every) for s in snrs["show"]]; wrong = sum(d[k][2] for d in R for k in d if k[0] == n)
        print(f"{n:15}{z[5]:>7}{z[0]:>6}{z[1]:>5.1f}{z[2]:>8.1f}{z[3]:>7.0f}{z[4]:>9.0f} |" + "".join(f"{100 * v[4] / v[3]:>5.0f}" for v in e) + " |" + "".join(f"{rate(n, s, every):>6.0f}" for s in snrs["show"]) + (f"{wrong:>8.0f}" if wrong else ""))
    rng = np.random.default_rng(0); draws = rng.integers(0, len(R), (300, len(R)))
    for title, use in (("average", lambda n, s: s), ("peak", lambda n, s: at_peak(s, shapes[n][2]))):
        if any((n, use(n, s)) not in R[0] for n in names for s in snrs["show"]): continue
        print(f"\nBest mode of each family at equal {title.upper()} power, useful bit/s [90% range over recordings]")
        for fam in dict.fromkeys(shapes[n][5] for n in names):
            mine = [n for n in names if shapes[n][5] == fam]; line = []
            for s in snrs["show"]:
                b = max(mine, key=lambda n: rate(n, use(n, s), every)); lo, hi = np.percentile([max(rate(n, use(n, s), i) for n in mine) for i in draws], [5, 95])
                line.append(f"{s:g} dB: {rate(b, use(b, s), every):.0f} [{lo:.0f}-{hi:.0f}] {b}" if rate(b, use(b, s), every) else f"{s:g} dB: 0")
            print(f"  {fam:7}" + " | ".join(line))


def at_peak(s, peak): return round(s - peak, 1)              # average SNR of a signal whose peak is at s


def check(jobs):
    """Known answers: tone errors in white noise against theory, and DATAC3 through our slot against the built-in one."""
    import tempfile
    rng = np.random.default_rng(1); T = modems.Tones(); fs = 48000; x = (rng.normal(size=60 * fs) + 1j * rng.normal(size=60 * fs)).astype(np.complex64); print("eight tones, no coding, white noise: SNR, symbol errors measured, expected")
    for snr in (-12, -9, -7):
        wrong = []
        for k in range(40):
            body = rng.bytes(T.bytes); f = rng.uniform(-2e4, 2e4); g = []
            def dec(y): n = np.arange(len(y)); z = resample_poly(y * np.exp(-2j * np.pi * (f * n / fs % 1)), 1, 6); return T.symbols(z, .5)
            wrong.append(np.mean(trial(x, fs, T.send(body), f, rng.uniform(1, 50), snr, k, dec, "steady") != np.frombuffer(body, np.uint8) % 8))
        print(f"  {snr:4} dB  {np.mean(wrong):.4f}  {T.expected(snr):.4f}")
    with tempfile.TemporaryDirectory() as d:
        names = []
        for i in range(jobs):
            v = rng.normal(size=2 * 60 * fs) * 1000; f = f"{d}/white{i}_14000000_2026-01-01T00:00:00.000Z.wav"; names.append(f)
            with wave_module.open(f, "wb") as w: w.setnchannels(2); w.setsampwidth(2); w.setframerate(fs); w.writeframes(v.astype("<i2").tobytes())
        S = (-3, 0, 3); print("DATAC3 on simulated paths: frames decoded of", 16 * jobs, "at", S, "dB")
        with ProcessPoolExecutor(jobs) as pool:
            for n in ("DATAC3", "slot-DATAC3", "slot-DATAC3x4"):
                r = [v for _, _, o in pool.map(one_recording, [(f, [n], {n: S}, 16, k, "simulated", OWN) for k, f in enumerate(names)]) for v in o]
                print(f"  {n:14}" + "  ".join(f"{sum(v[2] for v in r if v[1] == s):3.0f}, {np.mean([v[3] for v in r if v[1] == s]):4.1f} s each" for s in S))


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("recordings", nargs="*"); p.add_argument("--snrs", default="-6,-3,0,3,6,10,15,20"); p.add_argument("--each", type=int, default=4)
    p.add_argument("--levels", default="500"); p.add_argument("--jobs", type=int, default=6); p.add_argument("--out"); p.add_argument("--check", action="store_true", help="test the test-bed against known answers")
    p.add_argument("--modes", help="exactly these, instead of our own, DATAC3, DATAC4, --levels and all 500 Hz Data2G modes"); p.add_argument("--own", default=OWN, help="file holding our modems, laid out like modems.py")
    p.add_argument("--average-only", action="store_true", help="skip the equal-peak-power runs, which double the work for modes with a varying envelope")
    p.add_argument("--path", default="measured,simulated-even", help="one or more of " + ", ".join(paths.THROUGH) + ". simulated: 2 ms, 1 Hz; measured: real paths from paths.npz; steady: none; simulated-even: each frame evened to the same power, as measured is")
    a = p.parse_args()
    if a.check: return check(a.jobs)
    if not a.recordings: p.error("name at least one recording")
    show = [float(v) for v in a.snrs.split(",")]; own = ours(a.own)
    names = a.modes.split(",") if a.modes else [n for n in own if not n.startswith("slot-")] + ["DATAC4", "DATAC3"] + [l.name for l in LEVELS.values() if str(l.bw) in a.levels.split(",") or l.name in a.levels.split(",")] + DATA2G
    shapes = {n: (*shape(n, own), family(n, own)) for n in names}
    snrs = {n: sorted({*show, *([] if a.average_only else [at_peak(s, shapes[n][2]) for s in show])}) for n in names}
    J = [(r, names, snrs, a.each, k, path, a.own) for path in a.path.split(",") for k, r in enumerate(a.recordings)]
    with ProcessPoolExecutor(a.jobs) as pool: res = list(pool.map(one_recording, J))
    if a.out: json.dump(res, open(a.out, "w"), default=str)
    print(f"{a.each * len(a.recordings)} frames per cell, {len(a.recordings)} recordings. Percent decoded whole; then useful bit/s, at SNRs given as average power")
    for path in a.path.split(","): print(f"\n==== path: {path} ===="); score([r for r in res if r[1] == path], names, shapes, {"show": show})


if __name__ == "__main__":
    main()
