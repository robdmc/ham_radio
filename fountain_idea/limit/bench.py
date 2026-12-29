# /// script
# requires-python = ">=3.11"
# dependencies = ["numpy", "scipy", "numba"]
# ///
"""Shared benchmark: airtime a modem needs to deliver one message, on white noise and on typical HF fading channels.

  uv run --with numba --with numpy --with scipy python limit/bench.py --modem 8hs2 --channel awgn --snr -15 --trials 10 --jobs 2
  ... --modem mytrack.mymodem:factory      factory(size) from limit/mytrack/mymodem.py; it returns the modem
  ... --channel awgn,measured,moderate --snr=-12,-6,0      several cells in one go (write --snr=-12,... with the equals sign)
  ... --seed0 5000                         other messages, paths and noise; tune on one seed0, report on another
  ... --out results.jsonl                  append every cell, with its per-trial numbers

From Python:  import bench; r = bench.run(factory_or_name, "moderate", -6, 8, seed0=1000, jobs=2)     (a factory must be a top-level function)

A modem: .send(body) -> complex samples at 8 kHz centred on 0 Hz, any level, for as long as the sender would keep going;
         .receive(y, since) -> (body, seconds of airtime used) or something falsy. The frame starts at sample 2000 of y.
         Tries at `since` seconds or less may be skipped; the default `since` is the airtime Shannon's limit needs on that very path.

Channels (mean power gain 1):
  awgn        steady
  measured    the project's library of 111 paths measured on real links (explore/paths.py); each path scaled to mean gain 1
  quiet       two equal Rayleigh paths 0.5 ms apart, 0.1 Hz Doppler spread (2 sigma, Gaussian)
  moderate    1 ms, 0.5 Hz
  disturbed   2 ms, 1 Hz: the same model and settings as the project's "simulated" path (explore/datac.py:fade)

SNR: PEAK signal power over noise in 3 kHz. The signal is scaled to peak 1 here; `peak/avg` is what that costs in average power.
Trial i draws message, path and noise from seed0 + i in separate streams, so every modem meets the same ones, whatever its length.

Percentages of Shannon, all for 500 Hz: `white` = 500 log2(1 + 6 snr) at the mean SNR; `ergodic` = its average over the channel's
fading; `path` = the airtime the limit needs on the very paths drawn over the airtime taken. Few trials: trust `path`, the
others swing with the luck of the draw. An unread trial counts as the longest airtime tried and is marked *.
A claimed airtime is checked by decoding again with the audio cut off there; a claim that fails is marked ! and counts as unread.
"""
import argparse, functools, importlib, json, os, sys, tempfile, time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
for v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "VECLIB_MAXIMUM_THREADS", "NUMBA_NUM_THREADS"): os.environ.setdefault(v, "1")      # jobs = cores
os.environ.setdefault("NUMBA_CACHE_DIR", str(Path(tempfile.gettempdir()) / "limit-numba"))
import numpy as np

LIMIT = Path(__file__).resolve().parent
for p in (LIMIT.parent / "explore", LIMIT):
    if str(p) not in sys.path: sys.path.insert(0, str(p))

FS, LEAD, TAIL = 8000, 2000, 400
STEP, LASTS = 50, 150                                        # path points per second; seconds of path drawn (sends must be shorter)
TWO_PATH = {"quiet": (.0005, .1), "moderate": (.001, .5), "disturbed": (.002, 1.)}      # delay s, Doppler spread Hz
CHANNELS = ("awgn", "measured", *TWO_PATH)
BAND = np.arange(-245, 250, 10.)                             # Hz, where the response is averaged


# ---------------------------------------------------------------- modems

def today(size, **k):
    import cpm; return cpm.Cpm(size, 40., kind="8hs2", padding=False, **k)


def patient(size): return today(size, thrifty=False)


MODEMS = {"8hs2": today, "8hs2-patient": patient}            # patient: without the give-up-early rule


def factory(spec):
    if callable(spec): return spec
    if spec in MODEMS: return MODEMS[spec]
    module, name = spec.split(":"); return getattr(importlib.import_module(module), name)


# ---------------------------------------------------------------- channels

def draw(channel, rng):
    """(delays in s, gains: time points x delays). Does not depend on the signal."""
    n = LASTS * STEP + 1
    if channel == "awgn": return np.zeros(1), np.ones((n, 1), complex)
    if channel == "measured":                                # as explore/paths.py:replay: a link, then one of its paths, played back and forth
        import paths
        link = paths.library()[rng.integers(len(paths.library()))]; d, H, _ = link[rng.integers(len(link))]; T = len(H) - 1
        u = abs((np.arange(n) * paths.KEEP / STEP + rng.uniform(0, 2 * T)) % (2 * T) - T); d = d - d[0]; H = H / np.sqrt(np.mean(gain(d, H)))
        return d, np.array([np.interp(u, np.arange(T + 1), h) for h in H.T]).T
    delay, spread = TWO_PATH[channel]; m = 4 * n; f = np.fft.fftfreq(m, 1 / STEP); shape = np.exp(-f ** 2 / (4 * (spread / 2) ** 2)); shape /= np.sqrt(np.sum(shape ** 2))
    z = rng.normal(size=(2, m, 2)) @ [1, 1j] / np.sqrt(2) * shape
    return np.array([0, delay]), (np.fft.ifft(z, axis=1) * m)[:, :n].T / np.sqrt(2)


def gain(d, H): return abs(H @ np.exp(-2j * np.pi * np.outer(d, BAND))) ** 2


def through(x, d, H):
    n = len(x) + 200; X = np.fft.fft(np.pad(x, (0, 200))); f = np.fft.fftfreq(n, 1 / FS); t = np.arange(n) / FS * STEP; at = np.arange(len(H))
    return sum(np.interp(t, at, h) * np.fft.ifft(X * np.exp(-2j * np.pi * f * v)) for v, h in zip(d, H.T))


# ---------------------------------------------------------------- Shannon

def white(snr): return 500 * np.log2(1 + 6 * 10 ** (snr / 10))


@functools.lru_cache
def ergodic(channel, snr, draws=400):
    if channel == "awgn": return float(white(snr))
    if channel in TWO_PATH: g = -np.log((np.arange(20000) + .5) / 20000); return float(np.mean(500 * np.log2(1 + 6 * 10 ** (snr / 10) * g)))      # |H|^2 is exponential at every f and t
    rng = np.random.default_rng(0); return float(np.mean([np.mean(500 * np.log2(1 + 6 * 10 ** (snr / 10) * gain(d, H[::10]))) for d, H in (draw(channel, rng) for _ in range(draws))]))


def limit_airtime(d, H, snr, bits):
    """Seconds the limit needs for this many bits on this very path."""
    c = np.cumsum(np.mean(500 * np.log2(1 + 6 * 10 ** (snr / 10) * gain(d, H)), 1)) / STEP; return float(np.interp(bits, np.r_[0, c], np.arange(len(c) + 1) / STEP))


# ---------------------------------------------------------------- trials

@functools.lru_cache(maxsize=4)
def built(spec, size): return factory(spec)(size)


def trial(job):
    spec, channel, snr, seed, since, size, verify = job; m = built(spec, size); msg, path, noise = (np.random.default_rng([seed, k]) for k in range(3))
    body = msg.bytes(size); x = np.asarray(m.send(body)); peak = np.max(abs(x) ** 2); x = x / np.sqrt(peak); d, H = draw(channel, path); limit = limit_airtime(d, H, snr, 8 * size)
    longest = len(x) / FS; assert longest < LASTS, f"send lasts {longest:.0f} s; raise LASTS"
    y = np.r_[np.zeros(LEAD), through(x, d, H), np.zeros(TAIL)]; y = y + noise.normal(size=(len(y), 2)) @ [1, 1j] * np.sqrt(FS / 3000 / 10 ** (snr / 10) / 2)
    t0 = time.time(); r = m.receive(y, limit if since is None else since); work = time.time() - t0; ok = bool(r) and r[0] == body; false = False
    if ok and verify: q = m.receive(y[:LEAD + round((r[1] + .02) * FS)], r[1] * .999); false = not (q and q[0] == body)
    return dict(seed=seed, airtime=float(r[1]) if ok and not false else longest, read=ok and not false, wrong=bool(r) and not ok, false_claim=false, limit=limit, papr=float(-10 * np.log10(np.mean(abs(x) ** 2))), work=work)


def run(make_modem, channel, snr, trials, seed0=1000, since=None, size=128, jobs=2, verify=True):
    """One cell. Returns a dict: airtimes, read, mean airtime, bit/s, percentages, and the trials themselves."""
    J = [(make_modem, channel, snr, seed0 + i, since, size, verify) for i in range(trials)]
    if jobs > 1:
        with ProcessPoolExecutor(jobs) as pool: T = list(pool.map(trial, J))
    else: T = [trial(j) for j in J]
    a = np.array([t["airtime"] for t in T]); rate = 8 * size / a.mean()
    return dict(modem=make_modem if isinstance(make_modem, str) else make_modem.__name__, channel=channel, snr=snr, trials=trials, seed0=seed0, size=size, read=sum(t["read"] for t in T), wrong=sum(t["wrong"] for t in T),
                mean=float(a.mean()), se=float(a.std(ddof=1) / np.sqrt(trials)) if trials > 1 else None, bps=float(rate), pct_white=float(100 * rate / white(snr)), pct_ergodic=100 * rate / ergodic(channel, snr),
                pct_path=float(100 * np.mean([t["limit"] for t in T]) / a.mean()), papr=float(np.mean([t["papr"] for t in T])), work=float(np.mean([t["work"] for t in T])), each=T)


def line(r):
    marks = " ".join(f"{t['airtime']:.2f}" + ("" if t["read"] else "!" if t["false_claim"] else "*") for t in r["each"])
    return (f"{r['modem']} {r['channel']} {r['snr']:g} dB: read {r['read']}/{r['trials']}" + (f" ({r['wrong']} WRONG)" if r["wrong"] else "") + f", airtime {r['mean']:.2f} s" + (f" +-{r['se']:.2f}" if r["se"] is not None else "")
            + f", {r['bps']:.0f} bit/s = {r['pct_white']:.0f}% white, {r['pct_ergodic']:.0f}% ergodic, {r['pct_path']:.0f}% path; peak/avg {r['papr']:.2f} dB; {r['work']:.0f} s work/trial\n    {marks}")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); p.add_argument("--modem", default="8hs2"); p.add_argument("--channel", default="awgn"); p.add_argument("--snr", default="-12")
    p.add_argument("--trials", type=int, default=8); p.add_argument("--jobs", type=int, default=2); p.add_argument("--seed0", type=int, default=1000); p.add_argument("--since", type=float); p.add_argument("--size", type=int, default=128)
    p.add_argument("--no-verify", action="store_true"); p.add_argument("--out"); a = p.parse_args()
    for c in a.channel.split(","):
        for s in map(float, a.snr.split(",")):
            r = run(a.modem, c, s, a.trials, a.seed0, a.since, a.size, a.jobs, not a.no_verify); print(line(r), flush=True)
            if a.out: open(a.out, "a").write(json.dumps(r) + "\n")


if __name__ == "__main__": main()
