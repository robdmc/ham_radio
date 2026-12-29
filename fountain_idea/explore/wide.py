# /// script
# requires-python = ">=3.11"
# dependencies = ["numpy", "scipy", "numba"]
# ///
"""Today's modem with a faster clock, for wider channels: bits per second by path, signal level and receiver.

  uv run explore/wide.py 70cm [--each 20] [--jobs 6] [--smoke] [--noise white|impulses] [--ppm .5] [--bytes 128] [--out FILE]
  uv run explore/wide.py rules                 each band's width and symbol rate against the FCC limits (47 CFR 97.307(f))

Bands: hf (2.8 kHz allowed), 6m and 2m (20 kHz), 1.25m and 70cm (100 kHz). The signal is cpm.py's, one carrier, constant power,
with the clock K times faster. That is today's sample stream played K times faster, so the modem here runs exactly as it is and
the path is stretched instead: echo delays x K, fading rate and tuning error / K. Seconds inside the modem are "modem time";
real time is modem time / K.

Receivers: `stock` is today's. `fitted` has its echo reach and the spacing of its path points sized for the band's worst path,
which is what the step from 500 Hz to 2.8 kHz needed.

Paths. hf: two equal echoes, each fading on its own (the usual good, moderate and poor). Above 30 MHz there are no recordings, so
the paths are the COST 207 models made for 900 MHz cellular: a town (echoes to 5 us) and hills (to 17 us), parked (things nearby
move at walking pace) or driving at 100 km/h. Treat them as a stand-in until something is measured on the air.
Noise: white, which suits a receiver's own noise at 70 cm. `impulses` adds clicks at 120 Hz (power lines), each 25 dB above the
noise in one symbol; a guess at man-made noise on 6 m and 2 m, not a measurement.
Signal level in dBm assumes a receiver noise figure of 6 dB and nothing else; on hf the scale is SNR in 3 kHz instead.

Not here: finding the signal (place known to 5 ms of modem time), clock slip, a real radio, and the cost of computing.
"""
import argparse, json, sys, time
from concurrent.futures import ProcessPoolExecutor
import numpy as np, scipy.fft as sf
from scipy.signal import welch

FS, R, LEAD, LONGEST = 8000, 800, 2000, 16.                  # modem samples/s; receiver samples/s; samples before the frame; modem seconds until the sender gives up
ECHO = lambda ms: [(0., 0.), (ms * 1e-3, 0.)]
TOWN = [(0., -3.), (.2e-6, 0.), (.5e-6, -2.), (1.6e-6, -6.), (2.3e-6, -8.), (5e-6, -10.)]                  # COST 207 typical urban: delay s, power dB
HILLS = [(0., 0.), (.1e-6, -1.5), (.3e-6, -4.5), (.5e-6, -7.5), (15e-6, -8.), (17.2e-6, -17.7)]            # COST 207 hilly terrain
HF = {"steady": None, "good": (ECHO(.5), .1, None), "moderate": (ECHO(1), .5, None), "poor": (ECHO(2), 1., None)}      # echoes, fading width Hz, or speed km/h
VHF = {"steady": None, "town, parked": (TOWN, None, 5), "town, driving": (TOWN, None, 100), "hills, driving": (HILLS, None, 100)}
BANDS = {"hf": (5.5, 14., 2800, None, HF), "6m": (39, 50., 20e3, 19600, VHF), "2m": (39, 146., 20e3, 19600, VHF),     # clock x, MHz, width allowed Hz, symbols/s allowed, paths
         "1.25m": (195, 223., 100e3, 56000, VHF), "70cm": (195, 432., 100e3, 56000, VHF)}                         # clocks: today's 500 Hz by the 26 dB rule, kept 2.5% inside the limit
NF, CLICKS = 6., (120., 25.)                                 # receiver noise figure dB; clicks per second and dB over the noise in one symbol


def width(path, mhz):
    """Fading width in Hz (two sigma of a Gaussian spectrum): given, or from speed, where the edge of the spread is speed / wavelength."""
    _, hz, kmh = path; return hz if kmh is None else np.sqrt(2) * kmh / 3.6 * mhz / 300


def fade(x, rng, echoes, spread):
    """x at FS through echoes [(delay s, power dB)], each fading on its own, `spread` Hz wide. Delays may be fractions of a sample. Average power kept."""
    import paths
    n = len(x) + int(max(d for d, _ in echoes) * FS) + 2; M = 1 << int(np.ceil(np.log2(4 * n))); H = np.exp(-np.fft.fftfreq(M, 1 / FS) ** 2 / (4 * (spread / 2) ** 2)); q = np.flatnonzero(H > 1e-6)
    X = np.pad(x, (0, n - len(x))); p = np.array([10 ** (db / 10) for _, db in echoes]); y = np.zeros(n, complex)
    for (d, _), w in zip(echoes, p / p.sum()):
        S = np.zeros(M, complex); S[q] = (rng.normal(size=len(q)) + 1j * rng.normal(size=len(q))) * H[q]; y += np.sqrt(w) * sf.ifft(S)[:n] * M / np.sqrt(2 * np.sum(H ** 2)) * paths.delayed(X, FS, d)
    return y


def fitted(band):
    """(echo copies either side, stretch of the path points) for the band's worst path. Today's receiver is (2, 1): two thirds of a symbol, fading about 1 Hz wide."""
    k, mhz, _, _, P = BANDS[band]; far = max(max(d for d, _ in p[0]) for p in P.values() if p); fast = max(width(p, mhz) for p in P.values() if p)
    return max(2, int(np.ceil(far * k * R)) + 1), float(np.clip(k / fast, 1, 6))


def receiver(kind, band):
    """Set the receiver afresh for each job: workers are reused."""
    import cpm, gmsk
    half, s = fitted(band) if kind == "fitted" else (2, 1.)
    cpm.TAPS = np.arange(-half, half + 1); cpm.NEAR = slice(half - 2, half + 3); gmsk.KNOT = .15 * s
    gmsk.ALIKE = lambda d: .75 * np.exp(-2 * (np.pi * .25 * d / s) ** 2) + .25 * np.exp(-2 * (np.pi * .8 * d / s) ** 2)
    return cpm


def one(job):
    band, kind, path, esn0, seed, noise, ppm, size = job; cpm = receiver(kind, band); k, mhz, _, _, P = BANDS[band]
    m = cpm.Cpm(size, LONGEST); rng = np.random.default_rng(seed); body = rng.bytes(size); x = m.send(body)
    if P[path]: x = fade(x, rng, [(d * k, db) for d, db in P[path][0]], width(P[path], mhz) / k)
    y = np.r_[np.zeros(LEAD), x, np.zeros(1600)]; y = y * np.exp(2j * np.pi * ppm * mhz / k * np.arange(len(y)) / FS); v = m.sps / 10 ** (esn0 / 10)
    y = y + np.sqrt(v / 2) * (rng.normal(size=len(y)) + 1j * rng.normal(size=len(y)))
    if noise == "impulses": at = np.flatnonzero(rng.random(len(y)) < CLICKS[0] / k / FS); y[at] += np.sqrt(v * 10 ** (CLICKS[1] / 10)) * np.exp(2j * np.pi * rng.random(len(at)))
    t0 = time.time(); r = m.receive(y); ok = bool(r) and r[0] == body
    return dict(band=band, kind=kind, path=path, esn0=esn0, seed=seed, noise=noise, ok=ok, wrong=bool(r) and not ok, t=r[1] if ok else None, cpu=time.time() - t0)


def show(res, band, size):
    import cpm
    k, _, _, _, P = BANDS[band]; rate = FS / cpm.KINDS["8hs2"][1] * k; es = sorted({r["esn0"] for r in res}); half, s = fitted(band)
    scale = ("SNR in 3 kHz, dB", [e + 10 * np.log10(rate / 3000) for e in es]) if band == "hf" else (f"signal, dBm (NF {NF:g} dB)", [e - 174 + NF + 10 * np.log10(rate) for e in es])
    print(f"\n{band}: clock x{k}, {rate:,.0f} symbols/s. Net kbit/s and packets read. fitted receiver: {2 * half + 1} echo copies (stock 5), path points x{s:.1f} apart")
    for p in P:
        print(f"\n  {p}\n    {scale[0]:<26}" + "".join(f"{v:>14.0f}" for v in scale[1]))
        for kind in ("stock", "fitted"):
            row = []
            for e in es:
                g = [r for r in res if (r["path"], r["kind"], r["esn0"]) == (p, kind, e)]; good = sum(r["ok"] for r in g)
                row.append(f"{k * 8 * size * good / sum(r['t'] if r['ok'] else LONGEST for r in g) / 1e3:>8.1f} {good:>2}/{len(g):<2}" if g else f"{'':>14}")
            print(f"    {kind:<26}" + "".join(row))
    print(f"\n  wrong answers: {sum(r['wrong'] for r in res)}; computing per packet: {np.mean([r['cpu'] for r in res]):.1f} s")


def rules():
    """Width by the 26 dB rule (as compare.shape: everything outside is 26 dB below the mean density inside) and symbol rate, against each band's limits."""
    import cpm
    rng = np.random.default_rng(0); m = cpm.Cpm(128, LONGEST); x = np.concatenate([m.send(rng.bytes(128)) for _ in range(6)])
    fr, p = welch(x, FS, "hann", 1024, return_onesided=False, detrend=False); o = np.argsort(abs(fr)); a, p = abs(fr[o]), p[o]
    c = np.cumsum(p); outside = np.maximum.accumulate(p[::-1])[::-1]; w = 2 * a[np.flatnonzero(np.r_[outside[1:], 0] <= c / np.arange(1, len(p) + 1) * 10 ** -2.6)[0]]
    top = 8 * 128 / m.first; print(f"today: {m.rate:.1f} symbols/s, {w:.0f} Hz wide by the 26 dB rule, {top:.0f} bit/s at best\n")
    print(f"{'band':<7}{'clock':>6}{'symbols/s':>11}{'width Hz':>10}{'allowed':>9}{'':>6}{'symbols/s allowed':>19}{'':>6}{'best kbit/s':>13}{'tuning it takes, ppm':>22}")
    for b, (k, mhz, wide, baud, _) in BANDS.items():
        print(f"{b:<7}{'x' + str(k):>6}{m.rate * k:>11,.0f}{w * k:>10,.0f}{wide:>9,.0f}{'ok' if w * k <= wide else 'over':>6}{baud or 'none':>19}{'' if not baud else 'ok' if m.rate * k <= baud else 'over':>6}{top * k / 1e3:>13.1f}{6.5 * k / mhz:>22.1f}")


if __name__ == "__main__":
    a = argparse.ArgumentParser(); a.add_argument("band", choices=[*BANDS, "rules"]); a.add_argument("--each", type=int, default=20); a.add_argument("--jobs", type=int, default=6); a.add_argument("--smoke", action="store_true")
    a.add_argument("--noise", default="white", choices=["white", "impulses"]); a.add_argument("--ppm", type=float, default=.5); a.add_argument("--bytes", type=int, default=128); a.add_argument("--out"); a = a.parse_args()
    sys.path.insert(0, __file__.rsplit("/", 1)[0])
    if a.band == "rules": rules(); sys.exit()
    es = [7.7, 17.7] if a.smoke else [-2.3, 2.7, 7.7, 12.7, 17.7, 22.7]; each = 2 if a.smoke else a.each; P = BANDS[a.band][4]
    jobs = [(a.band, kind, p, e, 1000 * i + j, a.noise, a.ppm, a.bytes) for i, p in enumerate(P) for kind in ("stock", "fitted") for e in es for j in range(each)]; res = []; t0 = time.time()
    with ProcessPoolExecutor(a.jobs) as ex:
        for i, r in enumerate(ex.map(one, jobs, chunksize=1)):
            res.append(r)
            if i % 40 == 39:
                print(f"{i + 1} of {len(jobs)}, {time.time() - t0:.0f} s", file=sys.stderr, flush=True)
                if a.out: json.dump(res, open(a.out, "w"))
    if a.out: json.dump(res, open(a.out, "w"))
    show(res, a.band, a.bytes); print(f"  {len(jobs)} packets in {time.time() - t0:.0f} s; noise: {a.noise}; tuning error {a.ppm:g} ppm")
