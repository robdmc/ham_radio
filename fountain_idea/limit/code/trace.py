"""Every pass of every try, with no give-up rule: one line of JSON per try, so that any rule and any step between tries can be replayed later.
Run: uv run --with numba --with numpy --with scipy python trace.py OUT SNR FROM STEP SEEDS(a:b) VARIANT LOOPS EXTRA [option=value ...]"""
import json, sys, time
import numpy as np, lowcode as lc

out, snr, since, step, seeds, variant, loops, extra = sys.argv[1], float(sys.argv[2]), float(sys.argv[3]), float(sys.argv[4]), sys.argv[5], sys.argv[6], int(sys.argv[7]), int(sys.argv[8]); opt = {a.split("=")[0]: float(a.split("=")[1]) for a in sys.argv[9:]}
m = lc.Cpm(128, opt.pop("longest", 60.), variant=variant, loops=loops, **opt); a, b = map(int, seeds.split(":"))
for i in range(a, b):
    rng = np.random.default_rng(i); body = rng.bytes(128); w = m.send(body); n = 2000 + len(w) + 400; y = np.zeros(n, complex); y[2000:2000 + len(w)] = w; y += (rng.normal(size=n) + 1j * rng.normal(size=n)) * np.sqrt(8000 / 3000 / 10 ** (snr / 10) / 2); y = m.front(y); left = extra; t = m.first * step ** np.ceil(np.log(since / m.first) / np.log(step) - 1e-9); got = None
    while t < m.seconds and left >= 0:
        s = round(t * m.rate) / m.rate; t0 = time.time(); r = m.attempt(y[:int((.25 + s + .014) * 8000) - 120], round(s * m.rate)); ok = r == body; tr = m.trace
        with open(out, "a") as f: f.write(json.dumps(dict(variant=variant + ''.join(f' {a}' for a in sys.argv[9:]), snr=snr, seed=i, t=round(s, 4), ok=ok, wrong=bool(r) and not ok, work=round(time.time() - t0, 2), trace=np.round(tr, 4).tolist())) + "\n")
        if ok and got is None: got = s
        left -= got is not None; t *= step
    print(variant, snr, i, got, flush=True)
