# /// script
# requires-python = ">=3.11"
# dependencies = ["numpy", "scipy", "numba"]
# ///
"""Whole exchanges with the stop signal (stop.py), both ends hearing real bands: when does the sender stop, and what does it cost?

  uv run explore/exchange.py two RECORDING.wav [...] [--snrs=-9,-3,3] [--back -6] [--radio slow] [--blocks 4] [--size 128] [--out FILE]
  uv run explore/exchange.py net RECORDING.wav [...] [--snrs=-9,-3,3] [--back -6] [--listeners 1,3] [--out FILE]

two: two stations, one frequency. The sender pauses on a timetable both know: the first stretch as long as the last "done" advised (4 s on a first
call), then GROW times as much in all at each pause. No reply means go on. The receiver answers "done" on the sender's frequency, or within
1 kHz on one it hears as clear. It knows the whole message by then, so it can tell whether the sender is still sending it, and answers again if so.
net: three stations on the internet send the same message at once on three frequencies, without pausing. The operator answers once the first is decoded, on
the frequency of their own request, or near it if that is no longer clear. Idle stations listen there and tell the senders.
--back: how much weaker the reply is than the message, dB. SNR: power in 3 kHz over the band's median noise, averaged over the path's fading.
The clock is simulated: decoding is taken to end DECODE seconds after the signal; the Python decoder is slower than that.
"""
import argparse, json, time
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
from pathlib import Path as File
import numpy as np, scipy.fft as sf
import cpm, datac, find, modems, paths, stop

CALL = "AA1AA"                                               # the receiving station
FS = 8000; COLD, GROW, MARGIN = 4., 1.5, 1.                  # first stretch on a first call, s; growth; first stretch advised / signal lately needed
DECODE, GUARD, NET = .3, 12, .3                              # s to finish decoding; symbols sent twice around a pause; s for a word to reach the senders and stop them
RADIOS = {"quick": (.02, .05, .15, .5, 1.6), "slow": (.05, .35, .15, 1., 2.4)}       # switching time from, to; a reply starts this long after the signal stops, from, to; whole pause (s)


@lru_cache
def model(size=128): return cpm.Cpm(size, max(16., size / 8.))


class Way:
    """One measured path, both directions, on one clock."""
    def __init__(self, rng):
        link = paths.library()[rng.integers(len(paths.library()))]; self.d, self.H, _ = link[rng.integers(len(link))]; self.H = self.H / np.sqrt(np.mean(np.sum(abs(self.H) ** 2, 1))); self.at = rng.uniform(0, 2 * len(self.H) / paths.KEEP)

    def __call__(self, w, t):
        T = len(self.H) - 1; X = np.pad(w, (0, 80)); u = abs(((np.arange(len(X)) / FS + t + self.at) * paths.KEEP) % (2 * T) - T)
        return sum(np.interp(u, np.arange(T + 1), self.H[:, i]) * paths.delayed(X, FS, v - self.d[0]) for i, v in enumerate(self.d))


class Place:
    """What one station hears around one frequency: a real band, noise in 3 kHz = 1, plus what is put on it."""
    def __init__(self, rec, f, t, secs):
        x, fs, *_ = datac.load(rec); f = f * fs; t = t * (len(x) / fs - secs - 2) + 1; y, _ = find.baseband(x, fs, f, t, secs); s = x[int(t * fs):int((t + min(secs, 20)) * fs)]; s = s[:len(s) // (fs // 100) * (fs // 100)].reshape(-1, fs // 100)
        self.y = y / np.sqrt(np.median(abs(sf.fft(s, axis=1)) ** 2) / np.log(2) / s.shape[1] ** 2 * 30)

    def put(self, w, t, snr, f=0.):
        i = round(t * FS); w = w[:max(0, len(self.y) - i)]; self.y[i:i + len(w)] += 10 ** (snr / 20) * w * np.exp(2j * np.pi * f * np.arange(len(w)) / FS)

    def cut(self, a, b): i = round(a * FS); return self.y[i:i + round((b - a) * FS)]

    def clear(self, t, back, skip=()):
        """Slots from clearest to busiest over the last `back` seconds; the first wins outright if nobody is heard there. 1 = plain noise."""
        z = self.cut(max(0, t - back), t); z = z[:len(z) // 15 * 15]; p = {s: np.mean(abs(stop.thin(z, s)) ** 2) / (stop.R / 3000) for s in stop.SLOTS if s not in skip}; return p


def order(p): return ([0] if p.get(0, 9) < 2 else []) + [s for s in sorted(p, key=p.get) if s != 0 or p.get(0, 9) >= 2]


def two(job):
    a, b, snr, back, radio, blocks, size, seed = job; rng = np.random.default_rng(seed); m = model(size); rate = m.rate; lo, hi, w0, w1, pause = RADIOS[radio]; f = rng.uniform(-.4, .4); secs = min(400., 20. + blocks * 2.2 * m.seconds)
    A, B = Place(a, f, rng.random(), secs), Place(b, f, rng.random(), secs); way = Way(rng); key = rng.uniform(lo, hi); off = rng.uniform(-20, 20); clock = 2.; first = COLD; seen = None; needs, out = [], []; old = None; t_cpu = 0
    for n in range(blocks):
        body = n.to_bytes(2, "big") + rng.bytes(m.bytes - 2); w = np.r_[m.send(body), np.zeros(GUARD * 30)]; ear = stop.Ear(CALL, body); got = None; tried = 0.; heard = false = False; replies = 0; began = clock; pieces = []; start = 0; end = first; air = 0.; dead = set(); lost = ghost = 0
        while True:
            stop_at = min(int(np.ceil(end * rate)), len(m.known)); tried_from = max(0, stop_at - GUARD) * 30; g = GUARD if start else 0; s = w[(start - g) * 30:(stop_at + GUARD) * 30]; A.put(way(s, clock), clock, snr, off); over = clock + len(s) / FS; air += len(s) / FS
            if over + pause + 1 > len(A.y) / FS - 1: return dict(job=job, out=out, ran_out=True)
            # ---- receiver
            say = None
            if seen is None:                                 # first call: find it, told nothing. Any stretch will do: where it stops says which one it was, so the timetable gives the rest
                due = clock + (g - start) * 30 / FS; z = A.cut(0, over + .1); z = np.r_[z, np.zeros(-len(z) % (3 * FS))]; h = [h for h in find.find(z.astype(np.complex64), FS, m)[0] if -.006 < h[0] - due < .014 and abs(h[1] - off) < 6]
                if h: seen = h[0][0] - due, h[0][1]
            if seen:
                dt, df = seen; base = began + dt; i = clock + dt + g * 30 / FS; L = (stop_at - start) * 30 / FS; pieces.append((i, i + L)); shift = lambda v: v * np.exp(-2j * np.pi * df * np.arange(len(v)) / FS)
                if len(pieces) == 1 and start: pieces = [(u + dt, v + dt) for u, v in marks] + pieces      # noticed late: the timetable says where the earlier stretches were
                if old is not None and start == 0:                       # could the message before still be going on? (it is not: the sender has moved on)
                    z = shift(A.cut(clock + dt, over)); ghost += stop.going(z, old) < 1e-4
                if got is None:
                    y = shift(np.concatenate([A.cut(base - modems.LEAD, base)] + [A.cut(*p) for p in pieces] + [A.cut(pieces[-1][1], pieces[-1][1] + GUARD * 30 / FS)])); c = time.process_time(); r = m.receive(y, tried); t_cpu += time.process_time() - c; tried = stop_at / rate
                    if r and r[0] == body: got = r[1]; needs.append(got); tip = stop.hint(m, MARGIN * np.mean(needs[-3:])); say = tip
                elif stop.going(shift(A.cut(clock + dt, over)), s) < 1e-4: say = tip      # still sending: they missed it
                else: lost += 1
            else: marks = (marks if start else []) + [(clock + g * 30 / FS, clock + g * 30 / FS + (stop_at - start) * 30 / FS)]
            if say is not None:
                p = A.clear(over + DECODE, DECODE - .05); q = A.clear(clock, 2.) if start else p; at = over + DECODE + key; slots = [v for v in order({v: max(p[v], q[v] if v else 0) for v in p}) if v not in dead] or [0]; slot = slots[0]; dead.add(slot); replies += 1
                r = stop.reply(CALL, body, say); B.put(way(r, at), at, snr + back, slot - 0.)
            # ---- sender: deaf until it has switched over
            y = B.cut(over + .1, over + pause - .1).copy(); odds, k, when, _ = ear.hear(y, w0 - .1 + .05, w1 - .1)
            clock = over + pause
            if odds < stop.BAR: heard = True; false = say is None or k != say; break
            if stop_at >= len(m.known): break
            start = stop_at; end = end * GROW; tried_from = (start - GUARD) * 30
        out.append(dict(need=got, air=air, wall=clock - began, heard=heard, false=false, replies=replies, lost=int(lost), ghost=int(ghost), first=first)); old = w[tried_from:]
        if false: break
        first = stop.ladder(m)[k] if heard else first
    return dict(job=job, out=out, seen=seen is not None, cpu=t_cpu)


def net(job):
    a, others, snr, back, listeners, seed = job; rng = np.random.default_rng(seed); m = model(); T0 = 3.; secs = T0 + m.seconds + 6; when = rng.random(); body = rng.bytes(m.bytes); w = m.send(body); fs = rng.permutation(np.arange(-.42, .42, .04))[:4]; got = []
    for f in fs[:3]:                                         # three senders, each its own path and strength
        P = Place(a, f, when, secs); s = snr + rng.normal(0, 4); off = rng.uniform(-20, 20); P.put(Way(rng)(w, T0), T0, s, off); n = len(P.y) // (3 * FS) * 3 * FS
        h = [h for h in find.find(P.y[:n].astype(np.complex64), FS, m)[0] if -.006 < h[0] - T0 < .014 and abs(h[1] - off) < 6]
        if h: y = P.cut(h[0][0] - modems.LEAD, len(P.y) / FS); r = m.receive(y * np.exp(-2j * np.pi * h[0][1] * np.arange(len(y)) / FS)); got.append(max(r[1], h[0][3]) if r and r[0] == body else np.inf)
        else: got.append(np.inf)
    need = min(got); own = Place(a, fs[3], when, secs); key = rng.uniform(.05, .35); ear = stop.Ear(CALL, body); ears = []; res = {}
    for i in range(max(listeners)): ears.append((Place(others[i % len(others)], fs[3], rng.random(), secs + 12), Way(rng), snr + back + rng.normal(0, 4)))
    replies = []
    if np.isfinite(need):
        at = T0 + need + DECODE + key; slots = order(own.clear(at, 3.))
        for j in range(4):                                   # again after a second, on another clear frequency, for as long as the senders go on
            t = at + j * (stop.SECS + 1.); k = 0
            for P, way, s in ears: P.put(way(stop.reply(CALL, body, k), t), t, s, slots[j % 2])
            replies.append(t)
    hear = []
    for P, _, _ in ears:                                     # each listens without a break, a second at a time
        hit = None
        for t in np.arange(T0 + .5, len(P.y) / FS - 2.6):
            odds, _, x, _ = ear.hear(P.cut(t, t + 2.3), .1, 1.1)
            if odds < stop.BAR: hit = t + x; break
        hear.append(hit)
    for K in listeners:
        v = [h for h in hear[:K] if h is not None]; t = min(v) if v else None; false = t is not None and not any(abs(t - r) < .06 for r in replies); end = t + stop.SECS + NET if v else np.inf
        res[K] = dict(false=false, end=min(end, T0 + m.seconds) - T0, stopped=end < T0 + m.seconds, replies=sum(r < end for r in replies))
    return dict(job=job, need=need, singles=got, res=res)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); p.add_argument("what", choices=("two", "net")); p.add_argument("recordings", nargs="+"); p.add_argument("--snrs", default="-9,-3,3"); p.add_argument("--back", type=float, default=-6)
    p.add_argument("--radio", default="slow", choices=RADIOS); p.add_argument("--blocks", type=int, default=4); p.add_argument("--size", type=int, default=128, help="bytes per block"); p.add_argument("--listeners", default="1,3"); p.add_argument("--jobs", type=int, default=7); p.add_argument("--seed", type=int, default=0); p.add_argument("--out"); a = p.parse_args(); snrs = [float(v) for v in a.snrs.split(",")]
    band = lambda r: File(r).name.split("_")[1]; mates = lambda r: [q for q in a.recordings if band(q) == band(r) and q != r] or [r]
    if a.what == "two": J = [(r, mates(r)[k % len(mates(r))], s, a.back, a.radio, a.blocks, a.size, 1000 * a.seed + k) for s in snrs for k, r in enumerate(a.recordings)]
    else: J = [(r, mates(r), s, a.back, [int(v) for v in a.listeners.split(",")], 1000 * a.seed + k) for s in snrs for k, r in enumerate(a.recordings)]
    with ProcessPoolExecutor(a.jobs) as pool: R = list(pool.map(two if a.what == "two" else net, J))
    if a.out: json.dump(R, open(a.out, "w"), default=float)
    (show_two if a.what == "two" else show_net)(R, snrs, a)


def show_two(R, snrs, a):
    print(f"two stations, {a.size}-byte blocks, {a.radio} radios, reply {a.back:+g} dB\n  SNR blocks  got  needed s/block  on air  clock  replies  replies missed  false stops  receiver wrongly thought it had stopped / was still going")
    for s in snrs:
        q = [v for r in R if r["job"][2] == s for v in r["out"]]; g = [v for v in q if v["need"]]; n = len(q)
        print(f"{s:5g} {n:6} {len(g):4} {np.mean([v['need'] for v in g]):15.1f} {np.mean([v['air'] for v in q]):7.1f} {np.mean([v['wall'] for v in q]):6.1f} {sum(v['replies'] for v in q):7} {sum(v['replies'] - v['heard'] for v in g):15} {sum(v['false'] for v in q):12} {sum(v['lost'] for v in q):8} / {sum(v['ghost'] for v in q)}   {8 * a.size * len(g) / sum(v['wall'] for v in q):.0f} bit/s; ran out {sum(bool(r.get('ran_out')) for r in R if r['job'][2] == s)}, not found {sum(not r.get('seen', True) for r in R if r['job'][2] == s)}")


def show_net(R, snrs, a):
    print(f"three senders, reply {a.back:+g} dB\n  SNR  tries  got  first copy after s   one sender alone: got, s |  listeners: stopped, on air s (after the copy), replies sent, false stops")
    for s in snrs:
        q = [r for r in R if r["job"][2] == s]; g = [r for r in q if np.isfinite(r["need"])]; one = [v for r in q for v in r["singles"]]; ok = [v for v in one if np.isfinite(v)]
        print(f"{s:5g} {len(q):6} {len(g):4} {np.mean([r['need'] for r in g]):15.1f} {len(ok) / len(one):18.0%} {np.mean(ok):6.1f}      | " + "   ".join(f"{K}: {sum(r['res'][K]['stopped'] for r in g)}, {np.mean([r['res'][K]['end'] for r in g]):.1f} (+{np.mean([r['res'][K]['end'] - r['need'] for r in g]):.1f}), {np.mean([r['res'][K]['replies'] for r in g]):.1f}, {sum(r['res'][K]['false'] for r in q)}" for K in g[0]["res"]))


if __name__ == "__main__": main()
