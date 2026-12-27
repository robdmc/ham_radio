# /// script
# requires-python = ">=3.11"
# dependencies = ["numpy", "scipy", "numba"]
# ///
"""Test signals for the native receiver, with what the Python receiver made of each: the same messages, paths and bands as explore/talk.py.

  uv run native/tools/corpus.py OUT_DIR RECORDING.wav [...] [--contacts 6] [--pages 6] [--snrs=-12,-6,0,6] [--jobs 6]

OUT_DIR/NNNN.c64: 8 kHz of band as complex64, little-endian. OUT_DIR/cases.json: for each, the block sent (after talk.mask), where and when it starts, and the Python
results: told (place and size given) and blind (talk.hear), each (ok, seconds of signal needed).
"""
import os
for v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "VECLIB_MAXIMUM_THREADS"): os.environ.setdefault(v, "1")
import argparse, json, sys, time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
HERE = Path(__file__).resolve().parent; sys.path.insert(0, str(HERE.parent.parent / "explore"))
import numpy as np, talk
from talk import FS, LEAD, SIZES, Road, band, hear, mask, model, told
import pred


def one(job):
    out, rec, what, k, snr, kind, seed, first = job; rng = np.random.default_rng([seed, k, what == "page"]); name, T = talk.TEXT[what][k % len(talk.TEXT[what])]; P = talk.reader(name if what == "contact" else None); A = P.copy(); rows = []
    for j, text in enumerate(T):
        text = pred.tidy(text); raw = A.send(text); size = next(s for s in SIZES if s >= len(raw)); m = model(size); sent = mask(raw + bytes(size - len(raw))); w = m.send(sent)
        longest = min(m.seconds, max(16., 6 * size * 8 / 60 / 10 ** (max(-12, min(snr, 0)) / 20))); w = w[:round(longest * FS)]; t0 = LEAD + rng.uniform(0, 1); off = rng.uniform(-1500, 1500); y = band(rec, rng, t0 + len(w) / FS + .5, off, True); w = Road(rng, kind, len(w) / FS + .1)(w); i = round(t0 * FS)
        y[i:i + len(w)] += 10 ** (snr / 20) * w * np.exp(2j * np.pi * off * np.arange(len(w)) / FS); file = f"{first + j:04}.c64"; y.astype("<c8").tofile(Path(out) / file)
        c = time.process_time(); a = told(y, longest, size, t0, off); c1 = time.process_time(); b = hear(y, longest); c2 = time.process_time(); good = lambda r: bool(r) and mask(r[0]) == sent
        rows.append(dict(file=file, what=what, snr=snr, kind=kind, size=size, chars=len(text), bytes=len(raw), sent=sent.hex(), t0=t0, off=off, longest=longest, seconds=len(y) / FS,
                         told=[good(a), a[1] if a else longest, c1 - c], blind=[good(b), b[1] if b else longest, c2 - c1], blind_find=b[2] if b else 0, blind_last=b[4] if b else 0))
    return rows


def main():
    p = argparse.ArgumentParser(); p.add_argument("out"); p.add_argument("recordings", nargs="+"); p.add_argument("--contacts", type=int, default=6); p.add_argument("--pages", type=int, default=6); p.add_argument("--snrs", default="-12,-6,0,6"); p.add_argument("--path", default="measured"); p.add_argument("--jobs", type=int, default=6); a = p.parse_args()
    Path(a.out).mkdir(parents=True, exist_ok=True); text = talk.prepare(a.contacts); J = []; n = 0
    for what in ("contact", "page"):
        for k in range(a.contacts if what == "contact" else a.pages):
            for kind in a.path.split(","):
                for s in a.snrs.split(","): J.append((a.out, a.recordings[(k * 7 + (what == "page")) % len(a.recordings)], what, k, float(s), kind, 0, n)); n += len(text[what][k % len(text[what])][1])
    with ProcessPoolExecutor(a.jobs, initializer=talk.ready, initargs=(text,)) as pool: R = [r for v in pool.map(one, J) for r in v]
    json.dump(R, open(Path(a.out) / "cases.json", "w"), indent=0); print(len(R), "cases")


if __name__ == "__main__": main()
