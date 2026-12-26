# /// script
# requires-python = ">=3.11"
# dependencies = ["numpy", "scipy", "numba"]
# ///
"""Real HF paths measured from decoded VARA frames, and a way to send any 500 Hz signal through them.

  uv run explore/paths.py measure RECORDING.wav [...] [--out paths.npz]                needs hits/*.jsonl beside each recording, from vara.py --out, named after it
  uv run explore/paths.py check                                                        known two-path channels: how well are they recovered?
  uv run explore/paths.py bias                                                         could rougher paths have been missed because no frame survived them?
  uv run explore/paths.py show                                                         what the library holds

A frame whose checksum passes tells us exactly what was sent. Fitting what arrived to delayed copies of it, with smoothly
changing strengths, gives the path. The number of delays and the smoothness are chosen by predicting 30 ms pieces left out
of the fit. paths.npz holds only the paths: no messages, no callsigns.

Limits: known only across the probe's 500 Hz; about 5 s each; echoes under 1 ms apart are not separated; fitting errors make
it unsafe for dense signals above about 20 dB SNR. Only paths that carried a frame are here. `bias` finds that this hides little:
the slow levels decode through far worse paths than these. stations.py checks the library against always-on time stations.
What it can't show is links nobody tried to use, so run a harsher simulated path too.
"""
import argparse, json, sys
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
from pathlib import Path
import numpy as np, scipy.fft as sf
from scipy.signal import resample_poly

HERE = Path(__file__).parent; LIBRARY = HERE / "paths.npz"
FS, PAD, HALF, STEP, KEEP = 1000, .1, 300, 1 / 600, 50      # fit rate; seconds kept each side; half width, Hz; delay step, s; stored path samples per second
KNOTS, SPANS, RIDGES = (.1, .3, 1.), ((0, 1), (-1, 3), (-2, 6)), (1e-3, 1e-2, 1e-1)
MIN_SNR = 2                                                  # dB in 3 kHz, signal over what the fit leaves; weaker probes mistake noise for fading
MOST = 40                                                    # paths kept per link: replay picks links evenly, so more would only swell the file

# ---------------------------------------------------------------- measuring


def limit(z, fs, half):
    Z = sf.fft(z); Z[abs(sf.fftfreq(len(z), 1 / fs)) > half] = 0; return sf.ifft(Z)


def delayed(s, fs, tau): return sf.ifft(sf.fft(s) * np.exp(-2j * np.pi * sf.fftfreq(len(s), 1 / fs) * tau))


def reference(level, body):
    """What was sent, at 1 kHz, starting PAD seconds in."""
    import vara
    w = resample_poly(vara.modulate(level, body), 1, 4); p = int(PAD * 3000); a = np.zeros(int((level.seconds + 2 * PAD + .1) * 3000), complex)
    m = min(len(w), len(a) - p); a[p:p + m] = w[:m]; return limit(a, 3000, HALF)[::3]


def splines(n, knot):
    T = n / FS; K = max(1, int(np.ceil(T / knot))); h = T / K; u = abs(np.arange(n)[:, None] / FS - np.arange(-1, K + 2) * h) / h
    return np.where(u < 1, 2 / 3 - u ** 2 + u ** 3 / 2, np.where(u < 2, (2 - u) ** 3 / 6, 0))


def align(y, s, span=.03, fmax=12):
    """The common delay and tuning error."""
    best = (0, 0, 0); n = 1 << int(np.ceil(np.log2(len(y) * 4))); fr = sf.fftfreq(n, 1 / FS)
    for tau in np.arange(-span, span, .5 / FS):
        A = abs(sf.fft(y * delayed(s, FS, tau).conj(), n)); A[abs(fr) > fmax] = 0; k = A.argmax()
        if A[k] > best[0]: best = (A[k], tau, fr[k])
    return best[1:]


def fit(y, s, active, folds=4):
    """(share left unexplained in pieces kept out of the fit, delays in s, path: time x delays). One sum per block serves every fold and ridge."""
    idx = np.flatnonzero(active); fold = (idx // int(.03 * FS)) % folds; yy = y[idx].astype(np.complex64); total = np.sum(abs(yy) ** 2); best = None
    for knot in KNOTS:
        B = splines(len(y), knot)
        for lo, hi in SPANS:
            d = np.arange(lo, hi) * STEP; m = B.shape[1] * len(d)
            if m > min(len(idx) // 4, 420): continue
            A = np.concatenate([B * delayed(s, FS, v)[:, None] for v in d], 1)[idx].astype(np.complex64)
            G = [A[fold == q].conj().T @ A[fold == q] for q in range(folds)]; v = [A[fold == q].conj().T @ yy[fold == q] for q in range(folds)]; Gs, vs = sum(G), sum(v)
            t = np.trace(Gs).real / m * np.eye(m, dtype=np.complex64)
            for r in RIDGES:
                e = sum(np.sum(abs(yy[fold == q] - A[fold == q] @ np.linalg.solve(Gs - G[q] + r * t, vs - v[q])) ** 2) for q in range(folds)) / total
                if best is None or e < best[0]: best = (float(e), d, B @ np.linalg.solve(Gs + r * t, vs).reshape(len(d), -1).T)
    return best


def recover(y, level, body):
    """Received audio at 1 kHz, starting PAD before the frame -> (SNR over the leftover in 3 kHz, tuning error, delays, path)."""
    s = reference(level, body); n = min(len(y), len(s)); y, s = y[:n], s[:n]; act = np.zeros(n, bool); act[int(PAD * FS):int((PAD + level.seconds) * FS)] = True
    tau, df = align(y * act, s); s = delayed(s, FS, tau); y = y * np.exp(-2j * np.pi * df * np.arange(n) / FS); miss, d, H = fit(y, s, act)
    x = sum(H[:, i] * delayed(s, FS, v) for i, v in enumerate(d)); left = np.mean(abs((y - x)[act]) ** 2) / (2 * HALF) * 3000
    return 10 * np.log10(np.mean(abs(x[act]) ** 2) / left), (tau, df), d, H[act]


def measure_one(job):
    import datac, vara
    rec = job; hits = Path(rec).parent / "hits"; x, fs, centre, t0 = datac.load(rec); lv = {l.name: l for l in vara.levels(500)}; out = []
    for h in {(r["level"], round(r["t"]), round(r["hz"] / 50)): r for r in map(json.loads, open_all(hits, rec)) if r.get("hex") and r["level"] in lv}.values():
        l = lv[h["level"]]; tries = []
        for off in (0,) if l.kind == "Fsk" else (0, -FS * 3 / 32, FS * 3 / 32):       # PSK also decodes one symbol rate off frequency, where the rebuilt waveform wouldn't fit
            z, _ = vara.cut(x, fs, h["hz"] + off - centre, h["t"] - PAD, l.seconds + 2 * PAD + .1); tries.append((recover(limit(z.astype(complex), 3000, HALF)[::3], l, bytes.fromhex(h["hex"])), off))
            if tries[-1][0][0] > 2 * MIN_SNR: break
        (snr, _, d, H), off = max(tries, key=lambda r: r[0][0]); h["hz"] += off
        q, _ = vara.cut(x, fs, h["hz"] - centre, h["t"], l.seconds); q = abs(sf.fft(q)) ** 2; f = abs(sf.fftfreq(len(q), 1 / 3000))       # strength without the fit: inside the channel against beside it
        beside = 10 * np.log10(max(np.mean(q[f < 250]) / (np.median(q[(f > 400) & (f < 1400)]) / np.log(2)) - 1, 1e-3) / 6)
        out.append((Path(rec).name.split("_")[0], h["hz"], float(snr), d, H[::FS // KEEP].astype(np.complex64), l.name, t0 + h["t"], beside))
    return out


def open_all(hits, rec): return [q for f in sorted(Path(hits).glob(Path(rec).stem + "*.jsonl")) for q in open(f)]


def measure(recordings, out, jobs):
    with ProcessPoolExecutor(jobs) as pool: got = [m for r in pool.map(measure_one, recordings) for m in r]
    session = lambda m: int(m[6] // 7200)                    # two hours: later is another path, even between the same stations
    good = sorted((m for m in got if m[2] > MIN_SNR), key=lambda m: (m[0], session(m), m[1])); strong = len(good); links, last = [], None
    for m in good:                                           # one link: same receiver and session, within 8 Hz (the two ends of a contact can be 12 Hz apart)
        if last is None or m[0] != last[0] or session(m) != session(last) or m[1] - last[1] > 8: last = m; links.append(0 if not links else links[-1] + 1)
        else: links.append(links[-1])
    kept = [i for k in dict.fromkeys(links) for v in [[i for i, q in enumerate(links) if q == k]] for i in np.array(v)[np.unique(np.linspace(0, len(v) - 1, min(len(v), MOST)).round().astype(int))]]
    good, links = [good[i] for i in kept], [links[i] for i in kept]
    data = dict(link=np.array(links), mhz=np.array([int(m[1] / 1e6) for m in good]), snr=np.array([m[2] for m in good], np.float32), level=np.array([m[5] for m in good]))
    for i, m in enumerate(good): data[f"d{i}"], data[f"h{i}"] = m[3].astype(np.float32), m[4]
    np.savez_compressed(out, **data); print(f"{len(got)} frames measured, {strong} above {MIN_SNR} dB, {len(good)} kept, {len(set(links))} links -> {out}")
    odd = sum(m[2] <= MIN_SNR and m[7] > MIN_SNR + 3 for m in got); print(f"of the {len(got) - strong} too weak to use, {odd} looked strong beside their channel, so the path (or a second signal), not weakness, spoiled the fit")

# ---------------------------------------------------------------- using


@lru_cache
def library():
    z = np.load(LIBRARY); links = {}
    for i, k in enumerate(z["link"]): links.setdefault(int(k), []).append((z[f"d{i}"], z[f"h{i}"], int(z["mhz"][i])))
    return list(links.values())


def even(x, y): return y * np.sqrt(np.sum(abs(x) ** 2) / np.sum(abs(y) ** 2))


def replay(x, rng):
    """x: complex baseband at 8 kHz, centred on 0. A link first, then one of its paths; played back and forth if x outlasts it."""
    link = library()[rng.integers(len(library()))]; d, H, _ = link[rng.integers(len(link))]; n = len(x) + 80; T = len(H) - 1
    u = abs((np.arange(n) / 8000 * KEEP + rng.uniform(0, 2 * T)) % (2 * T) - T); X = np.pad(x, (0, 80))
    return even(x, sum(np.interp(u, np.arange(T + 1), H[:, i]) * delayed(X, 8000, v - d[0]) for i, v in enumerate(d)))


def simulated(x, rng):
    import datac
    return datac.fade(x, rng)


SLOW = 3.4                                                   # dB, spread of a frame's mean power over ten minutes: the median of four time-station links (stations.py)


def slow(x, rng): return replay(x, rng) * 10 ** (rng.normal(0, SLOW) / 20) / np.exp((SLOW * np.log(10) / 10) ** 2 / 4)       # right on average, not frame by frame


THROUGH = {"measured-slow": slow, "simulated": simulated, "measured": replay, "steady": lambda x, rng: x, "simulated-even": lambda x, rng: even(x, simulated(x, rng))}


def stats(d, H, fs):
    """(delay spread ms, fading rate Hz, 5-95% power swing dB, unevenness across +-230 Hz dB)"""
    p = np.mean(abs(H) ** 2, 0); t = d * 1e3; m = (p * t).sum() / p.sum(); F = np.sum(abs(sf.fft(H * np.hanning(len(H))[:, None], axis=0)) ** 2, 1); f = sf.fftfreq(len(H), 1 / fs); c = (F * f).sum() / F.sum()
    g = np.sum(abs(H) ** 2, 1); R = abs(H[::max(1, fs // 50)] @ np.exp(-2j * np.pi * np.outer(d, np.arange(-230, 231, 20)))) ** 2
    return np.sqrt((p * (t - m) ** 2).sum() / p.sum()), 2 * np.sqrt((F * (f - c) ** 2).sum() / F.sum()), 10 * np.log10(np.percentile(g, 95) / np.percentile(g, 5)), np.median(10 * np.log10(R.max(1) / R.min(1)))


def show():
    print("link band paths | delay spread ms, fading Hz, swing dB, unevenness dB (medians)"); every = []
    for i, link in enumerate(library()):
        s = [stats(d, H, KEEP) for d, H, _ in link]; every += s; print(f"{i:4} {link[0][2]:3} {len(link):5} | " + "  ".join(f"{v:.2f}" for v in np.median(s, 0)))
    for q in (10, 50, 90): print(f"{q}% of paths    | " + "  ".join(f"{v:.2f}" for v in np.percentile(every, q, axis=0)))


def check_one(job):
    """Error in predicting a different signal through a path recovered from one noisy frame, relative to that signal's power."""
    import vara
    name, snr, spread, delay, seed = job; rng = np.random.default_rng(seed); lv = {l.name: l for l in vara.levels(500)}; l = lv[name]; s = reference(l, rng.bytes(l.bytes - 2)); n = len(s)
    g = np.exp(-sf.fftfreq(n, 1 / FS) ** 2 / (2 * (spread / 2) ** 2)); h = [sf.ifft(sf.fft(rng.normal(size=n) + 1j * rng.normal(size=n)) * g) for _ in "ab"]; h = [v / np.sqrt(2 * np.mean(abs(v) ** 2)) for v in h]
    act = slice(int(PAD * FS), int((PAD + l.seconds) * FS)); y = h[0] * s + h[1] * delayed(s, FS, delay); w = limit(rng.normal(size=n) + 1j * rng.normal(size=n), FS, HALF)
    y = y + w * np.sqrt(np.mean(abs(y[act]) ** 2) / 10 ** (snr / 10) * 2 * HALF / 3000 / np.mean(abs(w) ** 2)); _, (tau, df), d, H = recover(y, l, np.random.default_rng(seed).bytes(l.bytes - 2))
    o = lv["500/6"]; q = np.resize(reference(o, rng.bytes(o.bytes - 2)), n); t = (h[0] * q + h[1] * delayed(q, FS, delay))[act]; full = np.zeros((n, len(d)), complex); full[act] = H
    r = (sum(full[:, i] * delayed(q, FS, tau + v) for i, v in enumerate(d)) * np.exp(2j * np.pi * df * np.arange(n) / FS))[act]; return job[:4], np.mean(abs(t - r) ** 2) / np.mean(abs(t) ** 2)


def check(jobs):
    J = [(n, s, f, d, k) for n in ("500/1", "500/2", "500/3", "500/4") for s in (3, 10, 20) for f, d in ((.3, .001), (1, .002), (3, .002)) for k in range(8)]
    with ProcessPoolExecutor(jobs) as pool: R = list(pool.map(check_one, J, chunksize=4))
    print("probe  SNR  fading  echo | error on a different signal, dB (median)")
    for k in dict.fromkeys(r[0] for r in R): print(f"{k[0]:6}{k[1]:4} dB {k[2]:4} Hz {k[3] * 1e3:.0f} ms | {10 * np.log10(np.median([e for j, e in R if j == k])):6.1f}")


def survive(job):
    """Share of random frames that decode in white noise. path: a library index, or (fading Hz, echo s) for two equal simulated paths."""
    import datac, vara
    name, snr, path, count = job; l = next(l for l in vara.levels(500) if l.name == name); rng = np.random.default_rng(0); ok = 0; z = np.load(LIBRARY) if isinstance(path, int) else None
    for _ in range(count):
        body = rng.bytes(l.bytes - 2); w = resample_poly(vara.modulate(l, body), 2, 3)
        if z is None: y = datac.fade(w, rng, path[1], path[0])
        else: d, H = z[f"d{path}"], z[f"h{path}"]; T = np.arange(len(H)); X = np.pad(w, (0, 80)); y = sum(np.interp(np.arange(len(X)) / 8000 * KEEP, T, H[:, i]) * delayed(X, 8000, v - d[0]) for i, v in enumerate(d))
        y = np.pad(resample_poly(even(w, y), 3, 8), (600, 900)); n = len(y); y = y + np.sqrt(10 ** (-snr / 10) / 2) * (rng.normal(size=n) + 1j * rng.normal(size=n))
        r = vara.decode(y, 3000, l, 0, .2 + {"Fsk": 0, "Psk": 16 / 3000, "Ofdm": 8 / 3000}[l.kind] + .001); ok += bool(r) and r[0] == body
    return ok / count


def bias(jobs):
    z = np.load(LIBRARY); J = [(str(n), float(s), i, 12) for i, (n, s) in enumerate(zip(z["level"], z["snr"]))]; F, E = (1, 3, 10, 30), (.001, .004, .008)
    G = [(n, s, (f, e), 24) for n in ("500/1", "500/2", "500/3", "500/4", "500/5") for s in (-8, -4, MIN_SNR) for f in F for e in E]
    with ProcessPoolExecutor(jobs) as pool: own = list(pool.map(survive, J)); g = dict(zip(G, pool.map(survive, G, chunksize=4)))
    print(f"each kept path, sent new frames of the same level at the strength it was measured at: {np.mean(own):.0%} decode, worst path {min(own):.0%}")
    print(f"\nsimulated paths, % decoded. Rows: probe and SNR. Columns: fading {F} Hz, and within each an echo of {[int(e * 1e3) for e in E]} ms")
    for n, s in dict.fromkeys(k[:2] for k in G): print(f"{n:6}{s:4} dB | " + " | ".join(" ".join(f"{100 * g[n, s, (f, e), 24]:3.0f}" for e in E) for f in F))


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); p.add_argument("what", choices=("measure", "check", "bias", "show")); p.add_argument("recordings", nargs="*")
    p.add_argument("--out", default=str(LIBRARY)); p.add_argument("--jobs", type=int, default=6); a = p.parse_args()
    if a.what == "measure": measure(a.recordings, a.out, a.jobs)
    elif a.what == "show": show()
    else: (check if a.what == "check" else bias)(a.jobs)


if __name__ == "__main__": main()
