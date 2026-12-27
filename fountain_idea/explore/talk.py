# /// script
# requires-python = ">=3.11"
# dependencies = ["numpy", "scipy", "numba"]
# ///
"""End to end: text -> compressor -> modem -> fading path and a real band's noise -> find it blind -> decode -> decompress -> the same text?

  uv run explore/talk.py RECORDING.wav [...] [--snrs=-12,-6,0,6] [--path measured,simulated] [--what contact,page] [--out FILE]
  uv run explore/talk.py --show FILE [...]        the tables, from saved results

Contacts: the practice contacts in squeeze/test.json with real callsigns the compressor has not seen, that contact's source left out of its examples; both stations
remember what was said. Pages: six passages of Moby Dick (moby.txt, public domain), about 3,000 characters each, sent cold.
A message is one block, zeros added up to the next size in SIZES (the compressor ignores them). The receiver is told neither time, frequency (somewhere in 3 kHz),
size nor strength. The sender picks the quietest of five random spots. The receiver works on 8 kHz of band around the signal. The sender goes on until the receiver has the message: "on air" is the signal needed.
SNR: average signal power over the band's median noise, both in 3 kHz. The path may put any one message above or below that average.
Computing time is one core's, for our Python: "decode" is every try from the first notice to the text; "find" is listening for signals in 8 kHz of band.
"""
import os
for v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "VECLIB_MAXIMUM_THREADS"): os.environ.setdefault(v, "1")
import argparse, contextlib, json, random, sys, time
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
from pathlib import Path as File
import numpy as np, scipy.fft as sf
import cpm, datac, find, gmsk, paths
HERE = File(__file__).parent; sys.path.append(str(HERE / "squeeze"))
import made, pred
from case import natural

FS = 8000
SIZES = (8, 12, 16, 24, 32, 48, 64, 96, 128, 192, 256, 384, 512, 768, 1024, 1536)      # useful bytes per block
LEAD = 3.                                                    # s of band before the earliest start


@lru_cache
def model(size): return cpm.Cpm(size, max(16., size / 8.))


def mask(b):
    """Scrambles a block, differently for each size; twice gives it back. Without it the zeros added at the end make a wrong size look right: all zeros is a message at every size."""
    return (np.frombuffer(b, np.uint8) ^ np.random.default_rng(len(b)).integers(0, 256, len(b), np.uint8)).tobytes()


# ---------------------------------------------------------------- the path and the band


class Road:
    """A path as long as needed, mean power 1. measured: paths of one link, one after the other, half a second of overlap; simulated: two equal echoes 2 ms apart, fading at 1 Hz."""
    def __init__(self, rng, kind, secs):
        K = paths.KEEP; n = int(secs * K) + 2
        if kind == "simulated":
            f = sf.fftfreq(4 * n, 1 / K); g = np.exp(-f ** 2 / (4 * .5 ** 2)); H = sf.ifft((rng.normal(size=(2, 4 * n)) + 1j * rng.normal(size=(2, 4 * n))) * g, axis=1)[:, :n]; H /= np.sqrt(2 * np.sum(g ** 2) * 2) / (4 * n); self.parts = [(np.array([0, .002]), H.T, 0)]; return
        L = paths.library(); link = L[rng.integers(len(L))]; at, self.parts, lap = 0, [], K // 2
        while at < n:
            d, H, _ = link[rng.integers(len(link))]; H = H / np.sqrt(np.mean(np.sum(abs(H) ** 2, 1))); H = H[::-1] if rng.random() < .5 else H; up = np.sqrt(np.minimum(1, (np.arange(len(H)) + .5) / lap)); self.parts.append((d - d[0], H * (up if at else 1)[:, None] * up[::-1][:, None] if at else H * up[::-1][:, None], at)); at += len(H) - lap

    def __call__(self, w):
        X = np.pad(w, (0, 80)); out = np.zeros(len(X), complex); r = FS // paths.KEEP
        for d, H, at in self.parts:
            a = at * r; b = min(len(X), a + (len(H) - 1) * r)
            if a >= b: continue
            lo = max(0, a - 200); s = X[lo:b + 200]; u = np.arange(b - a) / r
            for i, v in enumerate(d): out[a:b] += np.interp(u, np.arange(len(H)), H[:, i]) * paths.delayed(s, FS, v)[a - lo:a - lo + b - a]
        return out


@lru_cache(1)
def tape(rec): return datac.load(rec)[:2]


def band(rec, rng, secs, off, clear=True):
    """secs of a real band, 8 kHz wide, with its median noise in 3 kHz = 1. The signal will be off Hz from the middle. clear: there the band was the quietest of five random spots over
    two seconds before the signal, as if the sender had listened first; otherwise any spot, taken or not."""
    x, fs = tape(rec); t = rng.uniform(1, len(x) / fs - secs - 2); F = rng.uniform(-.4, .4, 5) * fs; i = int((t + LEAD - 2) * fs); P = abs(sf.fft(x[i:i + 2 * fs])) ** 2; q = np.arange(-500, 501)
    f = min(F, key=lambda v: P[(q + round(2 * v)) % len(P)].sum()) if clear else F[0]; f -= off; f = np.clip(f, 4100 - fs / 2, fs / 2 - 4100); y, f = find.baseband(x, fs, f, t, secs); s = x[int(t * fs):int((t + min(secs, 20)) * fs)]; s = s[:len(s) // (fs // 100) * (fs // 100)].reshape(-1, fs // 100)
    return y / np.sqrt(np.median(abs(sf.fft(s, axis=1)) ** 2) / np.log(2) / s.shape[1] ** 2 * 30)


# ---------------------------------------------------------------- the receiver


def fits(m, l):
    """l: soft bits of the unknown symbols. How surely are they a block of m's size? The two halves of the code and the plain bits each say something about the message; for the wrong size they do not agree. (Standard deviations above chance, bits known so far)"""
    d = len(l); x = l * (1 - 2 * m.flip[:d]); k = m.code.k; L = np.bincount(m.code.order[:d * m.b], x.ravel(), 5 * k); u = L[:k]; pm = m.code.perm
    a = gmsk.siso(u, L[k:3 * k].reshape(2, k), gmsk.NXT, gmsk.OUT)[0] - u; b = np.empty(k); b[pm] = gmsk.siso(u[pm], L[3 * k:].reshape(2, k), gmsk.NXT, gmsk.OUT)[0]; b -= u; u, a, b = (np.tanh(v / 2) for v in (u, a, b))
    return sum(np.sum(p * q) / np.sqrt(np.sum(p * p * q * q) + 1e-9) for p, q in ((u, a), (u, b), (a, b))) / np.sqrt(3), gmsk.known_bits(x)


def worth(g, have, size):
    """Is a full try worth the computing? g: sureness of the size; have: bits heard / bits needed. Large blocks never decode much below 1, and the right size, once heard three times over, is never in doubt."""
    return g > 3 and have > (.7 if size < 200 else .88) and (have < 3 or g > 6)


def hear(y, longest):
    """y: 8 kHz of band. Listens as if live, trying again as the signal gets longer. (body padded with zeros, seconds of signal, computing: find, tries, last try) or None"""
    big = model(SIZES[-1]); c = time.process_time(); n = min(len(y), 15 * FS) // (3 * FS) * 3 * FS; hits = find.find(y[:n].astype(np.complex64), FS, big)[0]; c_find = (time.process_time() - c) * FS / n; spent = 0.      # finding: per second of band
    for t0, f, over, seen in hits[:4]:
        i = round((t0 - .25) * FS); z = y[max(0, i):]; z = np.r_[np.zeros(max(0, -i)), z] * np.exp(-2j * np.pi * f * np.arange(max(0, -i) + len(z)) / FS); c = time.process_time(); z = big.front(z); spent += time.process_time() - c; t = max(seen, model(SIZES[0]).first)
        sizes, sure = SIZES, 0
        while t <= longest and int((.264 + t) * FS) <= len(z):
            c = time.process_time(); n = round(t * big.rate); begun = big.begin(z[:int((.264 + t) * FS) - 120], n); known = big.known[:n]; l = np.clip(big.bits(begun[3][~known], begun[2][~known]), -40, 40); body = None
            G = sorted(((*fits(model(s), l), s) for s in sizes if model(s).first <= t <= model(s).seconds), reverse=True)
            for g, info, s in G[:2]:
                if worth(g, info / (8 * s + 24), s): body = model(s).attempt(None, n, begun=begun)
                if body: break
            c = time.process_time() - c; spent += c
            if body: return mask(body), t, c_find, spent, c
            wait = 1.05
            if G and G[0][0] > 10 and (len(G) < 2 or G[1][0] < 5):          # no doubt about the size, twice running: stop trying others, and don't look again until there could be enough
                sure = sure + 1 if sure and top == G[0][2] else 1; top = G[0][2]
                if sure > 1: sizes = (top,); wait = max(wait, .8 * .7 * (8 * top + 24) / G[0][1])
            if len(sizes) == 1 and G and G[0][1] > 2 * (8 * top + 24): sizes, sure, wait = SIZES, 0, 1.05      # it should have come by now: perhaps it is another size after all
            t = max(t * wait, t + .05)
    return None


# ---------------------------------------------------------------- messages


TEXT = {}                                                    # filled once, by prepare, and handed to every worker


def prepare(contacts):
    """The contacts to send, and those the compressor has read, by source. Real callsigns held back from training in the first; made-up ones in the second."""
    with contextlib.chdir(HERE / "squeeze"):
        T = {s: [natural(m) for m in v] for s, v in json.load(open("test.json"))["qso"].items()}; names = list(T); send = []
        for k in range(contacts): s = names[k % len(T)]; send.append((s, made.swap(T[s], random.Random(s + str(k // len(T))), made.held)))
        return dict(contact=send, page=[(f"page {i}", [t]) for i, t in enumerate((HERE / "moby.txt").read_text().split("\f"))], read={s: made.swap(v, random.Random(s)) for s, v in T.items()})


def ready(t): TEXT.update(t)


@lru_cache(3)
def reader(leave):
    """The compressor after reading the example contacts, one source left out, as in squeeze/test.py."""
    P = pred.load()
    for s, v in TEXT["read"].items():
        if s != leave:
            for m in v: P.read(m)
    return P


def told(y, longest, size, t0, f):
    """As hear, but given the place and the size: what does working blind cost?"""
    i = round((t0 - .25) * FS); z = y[i:] * np.exp(-2j * np.pi * f * np.arange(len(y) - i) / FS); r = model(size).receive(z[:round((longest + .264) * FS)]); return r and (mask(r[0]), r[1], 0., 0., 0.)


def one(job):
    rec, what, k, snr, kind, seed, given, busy = job; rng = np.random.default_rng([seed, k, what == "page"]); name, T = TEXT[what][k % len(TEXT[what])]; P = reader(name if what == "contact" else None); ends = [P.copy(), P.copy()]; out = []
    for j, text in enumerate(T):
        text = pred.tidy(text); A, B = ends[j % 2], ends[1 - j % 2]; keep = A.copy(); c = time.process_time(); raw = A.send(text); c1 = time.process_time(); size = next(s for s in SIZES if s >= len(raw)); m = model(size); w = m.send(mask(raw + bytes(size - len(raw)))); c2 = time.process_time()
        longest = min(m.seconds, max(16., 6 * size * 8 / 60 / 10 ** (max(-12, min(snr, 0)) / 20))) ; w = w[:round(longest * FS)]; t0 = LEAD + rng.uniform(0, 1); off = rng.uniform(-1500, 1500); y = band(rec, rng, t0 + len(w) / FS + .5, off, not busy); w = Road(rng, kind, len(w) / FS + .1)(w); i = round(t0 * FS)
        y[i:i + len(w)] += 10 ** (snr / 20) * w * np.exp(2j * np.pi * off * np.arange(len(w)) / FS); r = told(y, longest, size, t0, off) if given else hear(y, longest); c3 = time.process_time(); got = B.take(r[0]) if r else None; c4 = time.process_time(); ok = got == text
        if not ok: ends[j % 2] = keep                        # no "done" came back: the sender forgets it too
        if r and not ok: ends[1 - j % 2] = keep.copy()
        out.append(dict(chars=len(text), bytes=len(raw), size=size, ok=ok, wrong=bool(r) and not ok, air=r[1] if ok else longest, squeeze=c1 - c, modulate=c2 - c1, find=r[2] if r else 0, tries=r[3] if r else 0, last=r[4] if r else 0, unsqueeze=c4 - c3))
    return dict(job=job, name=name, out=out)


# ---------------------------------------------------------------- tables


def clock(out, pause=2.4, cold=4., grow=1.5):
    """Seconds by the clock with the pauses of exchange.py, reckoned rather than simulated, every "done" taken as heard: first stretch 4 s, then what lately sufficed; 1.5 times as much in all after each pause."""
    total, lately = 0., []
    for m in out:
        M = model(m["size"]); end = min(cold if not lately else M.first * 1.33 ** min(7, int(np.ceil(max(0, np.log(np.mean(lately[-3:])) / np.log(1.33))))), M.seconds); total += pause + .09
        while end < m["air"] and end < M.seconds: end *= grow; total += pause + .09
        total += min(end, M.seconds); lately.append(max(1, m["air"] / M.first))
    return total


def show(R):
    for kind in dict.fromkeys(r["job"][4] for r in R):
        print(f"\n==== {kind} paths ====\n{'':8}{'SNR':>4} {'got':>10} {'wrong':>5} {'chars/s':>8} {'bits/char':>9} {'on air, s: mean':>16} {'half under':>10} {'90% under':>10} {'with pauses':>12}   computing / airtime: {'send':>6} {'find':>6} {'decode':>6} {'all':>6}   last try, s")
        for what in ("contact", "page"):
            for s in sorted({r["job"][3] for r in R}):
                q = [r for r in R if r["job"][4] == kind and r["job"][3] == s and r["job"][1] == what]; v = [m for r in q for m in r["out"]]; g = [m for m in v if m["ok"]]
                if not v: continue
                air = np.array([sum(m["air"] for m in r["out"]) for r in q]); T = sum(m["air"] for m in g); snd = sum(m["squeeze"] + m["modulate"] for m in g) / T; fnd = np.mean([m["find"] for m in g]); dec = sum(m["tries"] + m["unsqueeze"] for m in g) / T
                print(f"{what:8}{s:4g} {len(g):5}/{len(v):<4} {sum(m['wrong'] for m in v):5} {sum(m['chars'] for m in g) / sum(m['air'] for m in v):8.0f} {8 * sum(m['bytes'] for m in v) / sum(m['chars'] for m in v):9.2f} {air.mean():16.1f} {np.median(air):10.1f} {np.percentile(air, 90):10.1f} {np.mean([clock(r['out']) for r in q]):12.1f} {snd:29.3f} {fnd:6.3f} {dec:6.3f} {snd + fnd + dec:6.3f} {np.mean([m['last'] for m in g]):13.2f}")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); p.add_argument("recordings", nargs="*"); p.add_argument("--snrs", default="-12,-9,-6,-3,0,3,6,10"); p.add_argument("--path", default="measured,simulated"); p.add_argument("--what", default="contact,page")
    p.add_argument("--contacts", type=int, default=22); p.add_argument("--pages", type=int, default=18); p.add_argument("--jobs", type=int, default=6); p.add_argument("--seed", type=int, default=0); p.add_argument("--told", action="store_true", help="give the receiver the place and the size, for comparison"); p.add_argument("--busy", action="store_true", help="send anywhere, without listening first"); p.add_argument("--out"); p.add_argument("--show", action="store_true"); a = p.parse_args()
    if a.show: return show([r for f in a.recordings for r in json.load(open(f))])
    J = [(a.recordings[(k * 7 + (what == "page")) % len(a.recordings)], what, k, float(s), kind, a.seed, a.told, a.busy) for what in a.what.split(",") for k in range(a.contacts if what == "contact" else a.pages) for kind in a.path.split(",") for s in a.snrs.split(",")]
    J.sort(key=lambda j: j[0])                               # so that each worker keeps one recording for a while
    with ProcessPoolExecutor(a.jobs, initializer=ready, initargs=(prepare(a.contacts),)) as pool: R = list(pool.map(one, J, chunksize=2))
    if a.out: json.dump(R, open(a.out, "w"), default=float)
    show(R)


if __name__ == "__main__": main()
