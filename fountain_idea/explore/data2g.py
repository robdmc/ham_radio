# /// script
# requires-python = ">=3.11"
# dependencies = ["numpy", "scipy", "numba"]
# ///
"""Blindly find Data2G signals (0.6.x and 1.0 beta) in a wideband IQ recording.

  uv run explore/data2g.py RECORDING.wav [--out HITS.jsonl] [--seconds N]
  uv run explore/data2g.py RECORDING.wav --inject 6 --seconds 100    also add known faded bursts at this SNR and score them

Run setup.sh first. Openings are found by correlation (datac.detect), then Data2G's own receiver reads each candidate.
Only a passed checksum counts. "unidentified" and "header only" are what noise and other signals look like; a session
whose connect call was not heard would also read as "unidentified", so those are kept in --out.
"""
import argparse, json, subprocess, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from types import SimpleNamespace
import numpy as np, scipy.fft as sf
from scipy.signal import resample_poly
import datac

VENDOR = Path(__file__).parent / "vendor"
VERSIONS = ("0.6", "1.0")
# half width searched (Hz), lowest score kept, longest burst (s). Scores set from known bursts in real 40 m noise
FAMILIES = {"w": (700, .20, 6), "w48": (1250, .16, 4), "n10": (300, .35, 16),
            "c32r62": (1100, .25, 10), "c8r50": (250, .30, 18), "c16r25": (250, .20, 33)}


def patterns(refs):
    """(patterns for the fast pass, patterns for the fine-grid pass)"""
    fast, fine = [], []
    for v, z in refs.items():
        for fam, (half, _, _) in FAMILIES.items():
            t = z["T:" + fam]; mode = lambda p, at=0: SimpleNamespace(name=f"{v}/{fam}", half=half, templates=[(p, at)])
            if fam in ("w", "w48", "n10"): fast.append(mode(t[-1344:], len(t) - 1344))      # the 0.168 s preamble ends the opening
            elif fam == "c32r62": fast.append(mode(t[:1280]))
            elif fam == "c8r50" and v == "0.6": fast.append(mode(t[:1920]))
            elif fam == "c16r25": fine.append(mode(t))         # in 1.0 every slow tone mode but c32r62 opens this way
    return fast, fine


def inject(x, fs, refs, snr, rng):
    """Add one faded burst per mode and version. SNR in 3 kHz against the band's median noise, as datac.inject."""
    x, truth, taken = x.copy(), [], []
    for v, z in refs.items():
        for key in z.files:
            if not key.endswith("#1"): continue
            w = resample_poly(np.pad(datac.fade(z[key], rng), (0, 80)), fs // 8000, 1); n = len(w)
            for _ in range(5000):
                i, f = int(rng.uniform(1, len(x) / fs - n / fs - 1.5) * fs), rng.uniform(-.4, .4) * fs
                if all(abs(f - g) > 2700 or i > j + m or j > i + n for g, j, m in taken): break
            else: raise RuntimeError("no room for the test bursts; use more --seconds")
            taken.append((f, i, n)); seg = x[i:i + n // fs * fs].reshape(-1, fs // 100)
            noise = np.median(abs(sf.fft(seg, axis=1)) ** 2) / np.log(2) / seg.shape[1] ** 2 * 30
            x[i:i + n] += (np.sqrt(noise * 10 ** (snr / 10)) * w * np.exp(2j * np.pi * (f * np.arange(n) / fs % 1))).astype(np.complex64)
            truth.append((v, key[:-2], f, i / fs))
    return x, truth


def read(x, fs, hit):
    """Data2G's own receiver on one candidate, centred on 1500 Hz audio."""
    _, name, f, t = hit; v, fam = name.split("/"); secs = FAMILIES[fam][2] + 2
    i0, n = int((t - 1) * fs), secs * fs; lo, hi = max(i0, 0), min(i0 + n, len(x))
    if hi <= lo: return ""
    y = np.zeros(n, np.complex64); y[lo - i0:hi - i0] = x[lo:hi]; X = sf.fft(y)
    k = np.arange(100 * secs, 2900 * secs); Y = np.zeros(secs * 8000, np.complex64); Y[k] = X[(k + round((f - 1500) * secs)) % n]
    a = sf.ifft(Y).real; a = (a * .05 / (a.std() + 1e-9)).astype(np.float32)
    r = subprocess.run([VENDOR / f"data2g-{v}/b/data2g-monitor", "--input-file", "-"], input=a.tobytes(), capture_output=True, check=True)
    return r.stdout.decode(errors="replace").strip()


def confirmed(text):
    """The bursts in a receiver report whose checksum passed."""
    bad = ("burst lost", "unidentified", "no decode")
    return [b for b in text.split("\n\n") if b.strip() and not any(w in b for w in bad)]


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("recording"); p.add_argument("--out"); p.add_argument("--seconds", type=float)
    p.add_argument("--inject", type=float, metavar="SNR"); p.add_argument("--threads", type=int, default=8)
    a = p.parse_args()
    x, fs, centre, _ = datac.load(a.recording)
    if a.seconds: x = x[:int(a.seconds * fs)]
    refs, truth = {v: np.load(VENDOR / f"data2g-{v}/bursts.npz") for v in VERSIONS}, []
    if a.inject is not None: x, truth = inject(x, fs, refs, a.inject, np.random.default_rng(7))
    t0 = time.time(); fast, fine = patterns(refs)
    floors = {f"{v}/{fam}": c[1] for v in VERSIONS for fam, c in FAMILIES.items()}
    hits = [h for modes, grid in ((fast, 6.6), (fine, 1.5)) for h in datac.detect(x, fs, modes, a.threads, grid, .7, floors)
            if h[0] <= 1.05]       # a true score can't pass 1; higher ones are rounding error next to very strong signals
    with ThreadPoolExecutor(a.threads) as pool: texts = list(pool.map(lambda h: read(x, fs, h), hits))
    if a.out:
        with open(a.out, "w") as f:
            for (score, name, hz, t), text in zip(hits, texts):
                f.write(json.dumps(dict(hz=round(centre + hz), t=round(t, 2), score=round(score, 3), family=name, text=text)) + "\n")
    good = [(h, b) for h, text in zip(hits, texts) for b in confirmed(text)]
    print(f"{Path(a.recording).name}: {len(x) / fs:.0f} s in {time.time() - t0:.0f} s, {len(hits)} candidates, {len(good)} checksum passes (a burst can appear twice)")
    if truth:
        for v, mode, f, t in truth:
            m = [text for h, text in zip(hits, texts) if h[1].startswith(v + "/") and abs(h[2] - f) < 60 and abs(h[3] - t) < .3]
            print(f"  {v} {mode:16} {'decoded' if any('TEST1' in s for s in m) else 'found, not decoded' if m else 'missed'}")
    for h, b in good:
        if "TEST1" not in b: print(f"{(centre + h[2]) / 1e6:.4f} MHz, window from {h[3] - 1:.1f} s, Data2G {h[1].split('/')[0]}\n{b}")


if __name__ == "__main__":
    main()
