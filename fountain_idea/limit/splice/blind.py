"""Does explore/find.py still find the stream when the known symbols are thinned?
blind.py OUT TRIALS DECODE stream,stream layout,layout channel:snr ...    stream: spliced (final_weak: 8 phases to 4.5 s, then 2) or eight (8 phases throughout); layout: opening-every, as 10-60; DECODE: signals a cell also read.
The finder is untouched. It is handed the 8-phase part only (View): its known runs, and that part's length. Signal at a random place in 16 s of white noise 8 kHz wide: start 1-3 s, +-3 kHz.
Reading: placed exactly; at the place found; and told the place up to 5 Hz and 5 ms wrong, as the project's test does."""
import json, os, sys; sys.path[:0] = ["limit", "explore"]
from concurrent.futures import ProcessPoolExecutor
import numpy as np, bench, find
from splice import pilots
FS = 8000; HEAR = 16
if os.environ.get("LONG"): find.WINDOWS = (.5, 1, 2, 4, 8, 16); HEAR = 26      # a finder that listens twice as long


class View:
    """What find.py asks of a modem, from the leading 8-phase part of a stream."""
    def __init__(self, m, opening):
        p = m.parts[0]; self.M, self.kind, self.sps, self.rate, self.run, self.v = p.M, p.kind, p.sps, p.rate, 5, m.v[:p.n]; k = m.known[:p.n]; self.seconds = p.n / p.rate
        self.starts = np.r_[np.arange(0, opening, 5), [i for i in range(opening, p.n - 5) if k[i] and not k[i - 1]]].astype(int)


def built(stream, layout, _={}):
    if (stream, layout) not in _:
        o, e = map(int, layout.split("-")); m = pilots.build(128, (e, 5), (e, 5), o, on=pilots.base.WEAK_END, plan=(("8hs2", None),) if stream == "eight" else None); _[stream, layout] = m, View(m, o)
    return _[stream, layout]


def one(job):
    stream, layout, channel, snr, seed, decode = job; m, view = built(stream, layout); msg, path, noise, place = (np.random.default_rng([seed, k]) for k in range(4)); body = msg.bytes(128); d, H = bench.draw(channel, path)
    t, f = round(place.uniform(1, 3) * FS) / FS, place.uniform(-3000, 3000); df, dt = place.uniform(-5, 5), round(place.uniform(-.005, .005) * FS) / FS; s = bench.through(np.asarray(m.send(body)), d, H); n0 = round(t * FS); x = np.zeros(n0 + len(s) + 8000, complex); x[n0:n0 + len(s)] = s; i = np.arange(len(x)) - n0; x = x * np.exp(2j * np.pi * f * i / FS)
    x = x + noise.normal(size=(len(x), 2)) @ [1, 1j] * np.sqrt(FS / 3000 / 10 ** (snr / 10) / 2); hits, first = find.find(x[:HEAR * FS].astype(np.complex64), FS, view); k = next((k for k, h in enumerate(hits) if -.006 < h[0] - t < .012 and abs(h[1] - f) < 6), None)
    r = dict(stream=stream, layout=layout, channel=channel, snr=snr, seed=seed, found=k is not None, best=k == 0, others=len(hits) - (k is not None), over=hits[k][2] if k is not None else 0., window=hits[k][3] if k is not None else None, dt=hits[k][0] - t if k is not None else None, df=hits[k][1] - f if k is not None else None)
    if decode:
        def read(t1, f1, since): j = round((t1 - .25) * FS); y = x[j:] * np.exp(-2j * np.pi * f1 * (np.arange(len(x) - j) + j - n0) / FS); q = m.receive(y, since); return float(q[1]) if q and q[0] == body else None
        r["exact"] = read(t, f, 1.); s = (r["exact"] or 5) * .8; r["told"] = read(t + dt, f + df, s); r["blind"] = read(hits[k][0], hits[k][1], s) if k is not None else None
    return r


def main():
    out, n, dec = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]); have = {}; seed0 = 3000; key = lambda r: (r["stream"], r["layout"], r["channel"], r["snr"], r["seed"])
    if os.path.exists(out):
        for l in open(out): r = json.loads(l); have[key(r)] = r
    f = open(out, "a")
    with ProcessPoolExecutor(2) as pool:
        for cell in sys.argv[6:]:
            c, s = cell.split(":"); s = float(s)
            for st in sys.argv[4].split(","):
                for la in sys.argv[5].split(","):
                    J = [(st, la, c, s, seed0 + i, i < dec) for i in range(n) if (st, la, c, s, seed0 + i) not in have or i < dec and "exact" not in have[st, la, c, s, seed0 + i]]
                    for r in pool.map(one, J): have[key(r)] = r; f.write(json.dumps(r) + "\n"); f.flush()
                    R = [have[st, la, c, s, seed0 + i] for i in range(n)]; G = [r for r in R if r["found"]]; txt = ""
                    if dec:
                        E = R[:dec]; txt = " | read exact/told/blind " + "/".join(str(sum(r[k] is not None for r in E)) for k in ("exact", "told", "blind")); both = [r for r in E if r["exact"] and r["told"] and r["blind"]]
                        if both: txt += " airtime " + " ".join(f"{np.mean([r[k] for r in both]):.2f}" for k in ("exact", "told", "blind"))
                    print(f"{st:8}{la:6} {c:9} {s:4g} dB  found {len(G):2}/{n}, first on the list {sum(r['best'] for r in R):2}, false {sum(r['others'] for r in R)}" + (f"; over {np.median([r['over'] for r in R]):.2f}, noticed after {np.mean([r['window'] for r in G]):.1f} s, time {1000 * np.mean([r['dt'] for r in G]):+.1f} rms {1000 * np.std([r['dt'] for r in G]):.1f} ms, freq rms {np.sqrt(np.mean([r['df'] ** 2 for r in G])):.2f} Hz" if G else "") + txt, flush=True)


if __name__ == "__main__": main()
