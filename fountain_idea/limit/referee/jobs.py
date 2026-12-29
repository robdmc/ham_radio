"""The trials of checks 2, 4, 5 and 6: each job a line in out/NAME.jsonl; jobs already there are skipped. jobs.py NAME[,NAME] HOUR: one process, stops at that local time"""
import sys, json, time; sys.path.insert(0, "limit")
from pathlib import Path
import bench, numpy as np
OUT = Path("limit/referee/out"); FS = 8000; near = []


class Seen(int):                                             # int == Seen asks Seen first: every comparison of the checksum is written down
    def __eq__(s, o): near.append(int(s) ^ int(o)); return int(s) == int(o)
    __hash__ = int.__hash__


def watch():
    import cpm, gmsk
    from referee import mods
    if getattr(watch, "on", False): return
    watch.on = True; f = gmsk.crc24; mods.M.crc24 = cpm.crc24 = lambda b: Seen(f(b)) if sys._getframe(1).f_code.co_name in ("loop", "attempt") else f(b)


def noise(rng, n, snr): return rng.normal(size=(n, 2)) @ [1, 1j] * np.sqrt(FS / 3000 / 10 ** (snr / 10) / 2)


def false_read(j):
    """kind noise: nothing sent; stops: the sender stops at `sent` s, noise goes on; other: a 32-byte message, read as 128 bytes."""
    watch(); m = bench.built("referee.mods:" + j["modem"], 128); msg, _, nz = (np.random.default_rng([j["seed"], k]) for k in range(3)); body = msg.bytes(128); N = int(j["secs"] * FS); near.clear(); tried = [0]; keep = m.attempt
    def attempt(*a, **k): tried[0] += 1; return keep(*a, **k)
    m.attempt = attempt; y = noise(nz, N, j["snr"])
    if j["kind"] == "stops": x = m.send(body)[:int(j["sent"] * FS)]; y[2000:2000 + len(x)] += x
    if j["kind"] == "other": x = bench.built("referee.mods:" + j["modem"], 32).send(body[:32])[:N - 2000]; y[2000:2000 + len(x)] += x
    r = m.receive(y); m.attempt = keep; w = set(near)
    return dict(read=bool(r), right=bool(r) and r[0] == body, at=r and r[1], tries=tried[0], checks=len(near), distinct=len(w), low8=sum(v & 255 == 0 for v in w), low12=sum(v & 4095 == 0 for v in w), top8=sum(v >> 16 == 0 for v in w))


def trial(j):
    """bench.trial with the received samples shifted in frequency (hz), in time (ms) or drifting (hz/s); direction by seed."""
    size = j.get("size", 128); m = bench.built("referee.mods:" + j["modem"], size); seed, snr = j["seed"], j["snr"]; msg, path, nz = (np.random.default_rng([seed, k]) for k in range(3)); body = msg.bytes(size); x = np.asarray(m.send(body)); x = x / np.max(abs(x)); d, H = bench.draw(j["channel"], path); limit = bench.limit_airtime(d, H, snr, 8 * size)
    y = np.r_[np.zeros(2000), bench.through(x, d, H), np.zeros(400)]; y = y + noise(nz, len(y), snr); s = 1 if seed % 2 else -1; t = (np.arange(len(y)) - 2000) / FS
    if j.get("hz") or j.get("drift"): y = y * np.exp(2j * np.pi * s * (j.get("hz", 0) * t + j.get("drift", 0) * t ** 2 / 2))
    v = s * round(j.get("ms", 0) * FS / 1000)
    if v > 0: y = np.r_[noise(np.random.default_rng([seed, 9]), v, snr), y]
    if v < 0: y = y[-v:]
    r = m.receive(y, limit); ok = bool(r) and r[0] == body; return dict(airtime=float(r[1]) if ok else len(x) / FS, read=ok, wrong=bool(r) and not ok, limit=limit)


def do(j):
    t0 = time.time(); r = (false_read if "kind" in j else trial)(j); return {**j, **r, "work": time.time() - t0}


def jobs(name):
    three, two = ("claimed", "patient", "today"), ("claimed", "patient")
    if name == "false":
        J = [dict(kind="noise", modem=m, seed=s, snr=0, secs=20 if s < 160 else 40) for s in range(200) for m in (("claimed", "today") if s < 40 else ("claimed",))]
        S = [dict(kind="stops", modem=m, seed=1000 + s, snr=-6 if s % 2 else -12, sent=2.4 if s % 2 else 5.5, secs=16) for s in range(24) for m in ("claimed", "today")]
        return [dict(kind="other", modem=m, seed=2000 + s, snr=0, secs=16) for s in range(24) for m in ("claimed", "today")] + S + J
    if name == "fresh":
        C = [("awgn", -15), ("awgn", -12), ("awgn", -6), ("awgn", 0)] + [(c, s) for c in ("measured", "disturbed") for s in (-12, -6, 0)]; return [dict(modem=m, channel=c, snr=s, seed=9000 + i) for i in range(40) for c, s in C for m in three]
    if name == "off":
        A = [dict(hz=5, ms=5), dict(hz=2, ms=1), dict(drift=.1)]; return [dict(modem=m, channel=c, snr=s, seed=9000 + i, **a) for i in range(24) for a in A for c in ("awgn", "disturbed") for s in (-12, -6) for m in two]
    if name == "size": return [dict(modem=m, channel="awgn", snr=s, seed=9000 + i, size=z) for i in range(8) for z, s in ((32, -12), (32, -6), (512, -6), (512, 0)) for m in two]
    if name == "scaled": return [dict(j, modem="scaled") for j in sorted(jobs("size"), key=lambda j: (j["seed"], -j["size"])) if j["modem"] == "claimed"]
    if name == "late": return sorted(jobs("fresh"), key=lambda j: -j["seed"] if j["seed"] < 9026 else 0)      # the fresh seeds from 9025 downwards


if __name__ == "__main__":
    KEYS = ("kind", "modem", "channel", "seed", "snr", "secs", "sent", "size", "hz", "ms", "drift"); line = lambda v: json.dumps({k: v[k] for k in KEYS if k in v}, sort_keys=True); last = float(sys.argv[2])      # last: local time in hours at which to stop
    for name in sys.argv[1].split(","):
        for j in jobs(name):
            f = OUT / ({'late': 'fresh', 'scaled': 'size'}.get(name, name) + '.jsonl')
            if f.exists() and line(j) in {line(json.loads(l)) for l in open(f)}: continue
            c = time.localtime()
            if c.tm_hour + c.tm_min / 60 >= last: sys.exit("time is up")
            r = json.dumps(do(j)) + "\n"; open(f, "a").write(r)
