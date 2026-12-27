# /// script
# requires-python = ">=3.11"
# dependencies = ["numpy", "scipy", "numba"]
# ///
"""Whole-band test files for the native receiver: real band recordings with our signals added at random places, and what the Python finder and decoder make of them.

  uv run native/tools/wide.py OUT_DIR RECORDING.wav [...] [--seconds 120] [--each 4] [--snrs=-12,-9,-6,0] [--stack 4] [--jobs 5]

OUT_DIR/NAME.wav: 16-bit I/Q like the recordings. OUT_DIR/NAME.json: the signals put in (block as sent, size, start, frequency from the middle, SNR) with the Python results:
found (blind search of the whole file), told (decoder given place and size: ok, seconds of signal needed). --stack 4 also makes files four times as wide, four recordings side by side.
"""
import os
for v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "VECLIB_MAXIMUM_THREADS"): os.environ.setdefault(v, "1")
import argparse, json, sys, time, wave
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
HERE = Path(__file__).resolve().parent; sys.path.insert(0, str(HERE.parent.parent / "explore"))
import numpy as np
from scipy.signal import resample_poly
import compare, datac, find, talk

SIZES = talk.SIZES[:11]                                      # up to 256 bytes: whole frames of 16 to 32 s fit in a short file


def one(job):
    out, recs, seconds, each, snrs, seed = job; rng = np.random.default_rng(seed); X = []
    for r in recs: x, fs, *_ = datac.load(r); X.append(x[:int(seconds * fs)].copy())
    if len(X) > 1:                                           # side by side: each raised to the wider rate and moved to its own place
        k = len(X); n = len(X[0]) * k; t = np.arange(n) / (fs * k); x = sum(resample_poly(v, k, 1).astype(np.complex64) * np.exp(2j * np.pi * ((i - (k - 1) / 2) * fs) * t).astype(np.complex64) for i, v in enumerate(X)); fs *= k
    else: x = X[0]
    put = []; secs = len(x) / fs
    while len(put) < each * len(snrs):
        size = int(rng.choice(SIZES)); m = talk.model(size); t, f = rng.uniform(1, secs - m.seconds - 1.5), rng.uniform(-.44, .44) * fs
        if any(abs(f - p["f"]) < 700 and abs(t - p["t"]) < max(m.seconds, p["secs"]) + 1 for p in put): continue
        snr = snrs[len(put) % len(snrs)]; sent = talk.mask(rng.bytes(size)); w = m.send(sent); w = w / np.sqrt(np.mean(abs(w) ** 2)); got = {}
        compare.trial(x, fs, w, f, t, snr, int(rng.integers(1 << 31)), lambda y: got.update(y=y), "measured"); a = int(t * fs) - int(.5 * fs); x[a:a + len(got["y"])] = got["y"]; put.append(dict(sent=sent.hex(), size=size, snr=snr, t=t, f=f, secs=m.seconds))
    name = Path(recs[0]).stem.replace(":", "") + (f"_x{len(recs)}" if len(recs) > 1 else ""); peak = abs(np.r_[x.real, x.imag]).max(); x = x * min(1., 30000 / peak)
    with wave.open(str(Path(out) / (name + ".wav")), "wb") as wv: wv.setnchannels(2); wv.setsampwidth(2); wv.setframerate(fs); wv.writeframes(np.c_[x.real, x.imag].round().astype("<i2").tobytes())
    c = time.process_time(); H, first = find.find(x, fs, talk.model(talk.SIZES[-1])); cost = time.process_time() - c
    for p in put:
        k = next((k for k, h in enumerate(H) if -.006 < h[0] - p["t"] < .012 and abs(h[1] - p["f"]) < 6), None); p["found"] = None if k is None else dict(over=H[k][2], window=H[k][3], dt=H[k][0] - p["t"], df=H[k][1] - p["f"])
        y, g = find.baseband(x, fs, p["f"], p["t"] + .25 - 3., p["secs"] + 3.5); r = talk.told(y, p["secs"], p["size"], 3., p["f"] - g); p["told"] = [bool(r) and r[0] == talk.mask(bytes.fromhex(p["sent"])) and True, r[1] if r else p["secs"]] if r else [False, p["secs"]]
    others = [h for h in H if not any(-.006 < h[0] - p["t"] < .012 and abs(h[1] - p["f"]) < 6 for p in put)]
    json.dump(dict(fs=fs, seconds=secs, signals=put, others=others, first=first, find_cost=cost / secs), open(Path(out) / (name + ".json"), "w"), indent=1, default=float); return name, len(put), sum(p["found"] is not None for p in put), len(others)


def main():
    p = argparse.ArgumentParser(); p.add_argument("out"); p.add_argument("recordings", nargs="+"); p.add_argument("--seconds", type=float, default=120); p.add_argument("--each", type=int, default=4); p.add_argument("--snrs", default="-12,-9,-6,0"); p.add_argument("--stack", type=int, default=0); p.add_argument("--jobs", type=int, default=5); a = p.parse_args()
    Path(a.out).mkdir(parents=True, exist_ok=True); snrs = [float(v) for v in a.snrs.split(",")]; J = [(a.out, [r], a.seconds, a.each, snrs, k) for k, r in enumerate(a.recordings)]
    if a.stack: J += [(a.out, a.recordings[i:i + a.stack], a.seconds, a.each * a.stack, snrs, 1000 + i) for i in range(0, len(a.recordings) - a.stack + 1, a.stack)][:2]
    with ProcessPoolExecutor(a.jobs) as pool:
        for r in pool.map(one, J): print(*r, flush=True)


if __name__ == "__main__": main()
