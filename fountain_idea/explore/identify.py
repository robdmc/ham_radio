# /// script
# requires-python = ">=3.11"
# dependencies = ["numpy", "scipy"]
# ///
"""Blindly find FT8, FT4 and WSPR in a wideband IQ recording, then check each hit with WSJT-X.

  uv run explore/identify.py k3gmq_14096000_2026-12-25T19:43:55.000Z.wav

The search covers every frequency and is not told where the usual ones are. It does use the clock: these modes start
on fixed UTC slots, and only starts within about 3 s of a slot are searched. (datac.py searches every moment.)
WSJT-X is run only around blind hits, so signals elsewhere are not counted as missed.
WSJT-X's own decoders, whose messages carry checksums or strong coding, are the judge.
"""
import json, re, subprocess, sys, tempfile, wave
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path
import numpy as np, scipy.fft as sf

APP = Path("/Applications/wsjtx.app/Contents/MacOS")
# symbol seconds, tones, slot seconds, total symbols, {symbol: sync tone}, threshold
C8, C4 = (3, 1, 4, 0, 6, 5, 2), ((0, 1, 3, 2), (1, 0, 2, 3), (2, 3, 1, 0), (3, 2, 0, 1))
MODES = {
    "FT8": (0.16, 7, 15, 79, {b + i: t for b in (0, 36, 72) for i, t in enumerate(C8)}, 0.36),
    "FT4": (0.048, 4, 7.5, 105, {b + i: t for b, c in zip((1, 34, 67, 100), C4) for i, t in enumerate(c)}, 0.60),
}
WSPR_SYNC = [int(c) for c in
    "110000001000111000100101111000000010010100000010110011010001101000011010101010010010110001101010001000"
    "001001001110110011010001110000010100110000000110101100011000"]


def load(path):
    centre, stamp = re.search(r"_(\d+)_(\d{4}-.*Z)\.wav$", Path(path).name).groups()
    t0 = datetime.fromisoformat(stamp.replace("Z", "+00:00")).timestamp()
    with wave.open(str(path)) as w:
        fs = w.getframerate()
        x = np.frombuffer(w.readframes(w.getnframes()), "<i2").astype(np.float32)
    return x[::2] + 1j * x[1::2], fs, int(centre), t0


def peaks(score, extra, threshold, reach):
    """Local maxima along frequency, strongest first."""
    found, s = [], score.copy()
    for i in np.argsort(-s)[: int((s > threshold).sum())]:
        if s[i] > threshold:
            found.append((int(i), float(score[i]), extra[i]))
            s[max(0, i - reach): i + reach + 1] = 0
    return found


def find_ft(x, fs, t0, mode):
    """Correlate against the sync tones at every frequency (half-tone steps) and start time."""
    sym, tones, slot, total, sync, threshold = MODES[mode]
    n, pad, hop = round(sym * fs), 2 * round(sym * fs), round(sym * fs / 4)
    win = np.hanning(n).astype(np.float32)
    hits, start = [], np.ceil(t0 / slot) * slot
    while start + total * sym + 1 < t0 + len(x) / fs:
        first = max(0, round((start - 0.5 - t0) * fs))
        offsets = int(3.0 / (sym / 4))
        frames = min(offsets + 4 * total, (len(x) - first - n) // hop)
        P = np.empty((frames, pad), np.float32)
        for i in range(0, frames, 32):
            idx = [first + j * hop for j in range(i, min(i + 32, frames))]
            P[i:i + len(idx)] = np.abs(sf.fft(np.stack([x[k:k + n] * win for k in idx]), pad, axis=1, workers=4)) ** 2
        # share of the power that sits on the expected tone, averaged over sync symbols
        S = sum(np.roll(P, -2 * t, axis=1) for t in range(tones)) + 1e-9
        share = {t: np.roll(P, -2 * t, axis=1) / S for t in set(sync.values())}
        best, when = np.zeros(pad, np.float32), np.zeros(pad)
        for o in range(offsets):
            rows = [(o + 4 * k, t) for k, t in sync.items() if o + 4 * k < frames]
            if len(rows) < len(sync):
                break
            score = sum(share[t][r] for r, t in rows) / len(rows)
            better = score > best
            best[better] = score[better]
            when[better] = t0 + (first + o * hop) / fs - start
        freq = np.fft.fftfreq(pad, 1 / fs)
        order = np.argsort(freq)
        for i, s, dt in peaks(best[order], when[order], threshold, 3 if mode == "FT8" else 5):
            hits.append(dict(mode=mode, slot=float(start), f=float(freq[order][i]), dt=float(dt), score=s))
        start += slot
    return hits


def find_wspr(x, fs, t0):
    n = round(8192 / 12000 * fs); pad = 2 * n
    assert len(WSPR_SYNC) == 162
    sign = np.array(WSPR_SYNC, np.float32) * 2 - 1
    start = np.ceil(t0 / 120) * 120
    if start + 113 > t0 + len(x) / fs:
        return []
    best, when, win = np.zeros(pad, np.float32), np.zeros(pad), np.hanning(n).astype(np.float32)
    for dt in np.arange(0, 3.1, 0.34):
        first, total = round((start + dt - t0) * fs), np.zeros(pad, np.float32)
        for b in range(0, 162, 27):
            P = np.abs(sf.fft(np.stack([x[first + k * n: first + (k + 1) * n] * win for k in range(b, b + 27)]), pad, axis=1, workers=4)) ** 2
            p = [np.roll(P, -2 * t, axis=1) for t in range(4)]
            total += (sign[b:b + 27, None] * (p[1] + p[3] - p[0] - p[2]) / (sum(p) + 1e-9)).sum(0)
        better = total / 162 > best
        best[better], when[better] = total[better] / 162, dt
    freq = np.fft.fftfreq(pad, 1 / fs); order = np.argsort(freq)
    return [dict(mode="WSPR", slot=float(start), f=float(freq[order][i]), dt=float(d), score=s)
            for i, s, d in peaks(best[order], when[order], 0.28, 6)]


def audio(x, fs, t0, dial, start, seconds, path):
    """Upper-sideband audio at 12 kHz, as a radio tuned to `dial` (Hz from centre) would give."""
    i0, n = round((start - t0) * fs), round(seconds * fs)
    seg = np.zeros(n, np.complex64); a, b = max(i0, 0), min(i0 + n, len(x)); seg[a - i0:b - i0] = x[a:b]
    X = sf.fft(seg); m = round(seconds * 12000); Y = np.zeros(m, np.complex64)
    k = np.arange(round(100 * seconds), round(5000 * seconds)); Y[k] = X[(k + round(dial * seconds)) % n]
    y = sf.ifft(Y).real; y = (y / (y.std() + 1e-9) * 1500).clip(-32000, 32000).astype("<i2")
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(12000); w.writeframes(y.tobytes())


def decode(x, fs, t0, mode, dial, start, centre):
    """WSJT-X's messages in one 5 kHz window: [(Hz from centre, snr, dt, text)]"""
    with tempfile.TemporaryDirectory() as d:
        stamp = datetime.fromtimestamp(start, timezone.utc)
        wav = Path(d) / (stamp.strftime("%y%m%d_%H%M%S") + ".wav")
        audio(x, fs, t0, dial, start, {"FT8": 15, "FT4": 7.5, "WSPR": 120}[mode], wav)
        if mode == "WSPR":
            cmd = [APP / "wsprd", "-w", "-a", d, "-f", f"{(centre + dial) / 1e6:.6f}", wav]
        else:
            cmd = [APP / "jt9", {"FT8": "-8", "FT4": "-5"}[mode], "-d", "3", "-L", "200", "-H", "4900", "-e", APP, "-a", d, "-t", d, wav]
        out = subprocess.run([str(c) for c in cmd], cwd=d, capture_output=True, text=True, errors="replace", timeout=100).stdout
    found = []
    for line in out.splitlines():
        p = line.split(None, 5)
        if mode == "WSPR" and len(p) == 6 and re.match(r"\d+\.\d{4,}", p[3]):
            found.append((float(p[3]) * 1e6 - centre, int(float(p[1])), float(p[2]), " ".join(p[5].split()[0 if p[4].lstrip('-').isdigit() else 0:])))
        elif mode != "WSPR" and len(p) == 6 and p[4] in "~+" and "?" not in p[5]:
            found.append((dial + float(p[3]), int(p[1]), float(p[2]), " ".join(p[5][:37].split())))
    return found


def verify(x, fs, t0, centre, hits):
    """Decode a window around every hit. Marks hits, and returns decodes the search missed."""
    jobs = {}
    for h in hits:
        width = 200 if h["mode"] == "WSPR" else 4000
        key = (h["mode"], h["slot"], np.floor(h["f"] / width) * width - (1400 if h["mode"] == "WSPR" else 500))
        jobs.setdefault(key, []).append(h)
    with ThreadPoolExecutor(6) as pool:
        results = list(pool.map(lambda k: decode(x, fs, t0, k[0], k[2], k[1], centre), jobs))
    truth = {}
    for (mode, slot, _), found in zip(jobs, results):
        for f, snr, dt, text in found:
            truth.setdefault((mode, slot, text), (f, snr, dt))
    used = set()
    tol = {"FT8": 7, "FT4": 25, "WSPR": 6}
    for h in sorted(hits, key=lambda h: -h["score"]):
        near = [(abs(v[0] - h["f"]), k) for k, v in truth.items() if k[:2] == (h["mode"], h["slot"]) and k not in used
                and abs(v[0] - h["f"] - (2.2 if h["mode"] == "WSPR" else 0)) < tol[h["mode"]]]
        if near:
            k = min(near)[1]; used.add(k); h.update(text=k[2], snr=truth[k][1])
    return [dict(mode=k[0], slot=k[1], f=v[0], snr=v[1], text=k[2]) for k, v in truth.items() if k not in used]


def main():
    for path in sys.argv[1:]:
        x, fs, centre, t0 = load(path)
        print(f"\n== {Path(path).name}: {len(x) / fs:.0f} s, {(centre - fs / 2) / 1e3:.0f}-{(centre + fs / 2) / 1e3:.0f} kHz")
        hits = find_ft(x, fs, t0, "FT8") + find_ft(x, fs, t0, "FT4") + find_wspr(x, fs, t0)
        missed = verify(x, fs, t0, centre, hits)
        for mode in ("FT8", "FT4", "WSPR"):
            H = [h for h in hits if h["mode"] == mode]; ok = [h for h in H if "text" in h]; M = [m for m in missed if m["mode"] == mode]
            print(f"{mode}: {len(H)} found blind, {len(ok)} confirmed by WSJT-X, {len(M)} more decoded that the search missed")
            blocks = {}
            for h in H: blocks.setdefault(int((h["f"] + centre) // 1000), []).append(h)
            print("   found/confirmed by kHz: " + "  ".join(f"{k}:{len(v)}/{sum('text' in h for h in v)}" for k, v in sorted(blocks.items())))
        Path(path).with_suffix(".hits.json").write_text(json.dumps(dict(centre=centre, fs=fs, t0=t0, hits=hits, missed=missed)))


if __name__ == "__main__":
    main()
