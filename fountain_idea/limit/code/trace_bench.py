"""As trace.py, on the shared benchmark's signals (bench.py: same messages, paths and noise for the same seed). python trace_bench.py OUT CHANNEL SNR SEEDS(a:b) VARIANT LOOPS EXTRA [option=value ...]"""
import json, sys, time
sys.path.insert(0, ".."); import bench
import numpy as np, lowcode as lc
out, channel, snr, seeds, variant, loops, extra = sys.argv[1], sys.argv[2], float(sys.argv[3]), sys.argv[4], sys.argv[5], int(sys.argv[6]), int(sys.argv[7]); opt = {a.split("=")[0]: float(a.split("=")[1]) for a in sys.argv[8:]}; begin = opt.pop("from", None)
m = lc.Cpm(128, opt.pop('longest', 60.), variant=variant, loops=loops, **opt); a, b = map(int, seeds.split(":")); step = 1.025
for i in range(a, b):
    msg, path, noise = (np.random.default_rng([i, k]) for k in range(3)); body = msg.bytes(128); x = m.send(body); d, H = bench.draw(channel, path); limit = bench.limit_airtime(d, H, snr, 1024)
    y = np.r_[np.zeros(2000), bench.through(x, d, H), np.zeros(400)]; y = m.front(y + noise.normal(size=(len(y), 2)) @ [1, 1j] * np.sqrt(8000 / 3000 / 10 ** (snr / 10) / 2))
    left, got, t = extra, None, m.first * step ** max(0, np.ceil(np.log((limit * 1.1 if begin is None else max(begin, .01)) / m.first) / np.log(step)))
    while t < m.seconds and left >= 0:
        s = round(t * m.rate) / m.rate; t0 = time.time(); r = m.attempt(y[:int((.25 + s + .014) * 8000) - 120], round(s * m.rate)); ok = r == body
        with open(out, "a") as f: f.write(json.dumps(dict(variant=" ".join([variant, channel, *sys.argv[8:]]), snr=snr, seed=i, t=round(s, 4), ok=ok, wrong=bool(r) and not ok, work=round(time.time() - t0, 2), trace=np.round(m.trace, 4).tolist())) + "\n")
        if ok and got is None: got = s
        left -= got is not None; t *= step
    print(variant, channel, snr, i, got, flush=True)
