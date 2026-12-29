"""Check 1. `write DIR`: this process makes the signals as bench.trial does and saves the samples alone. `read DIR MODEM`: a fresh process reads them, starting from 0 s (the bench starts at the
Shannon airtime of that very path, which a real receiver does not know), prints one JSON line each. `bench DIR`: the bench's own answers for the same seeds."""
import sys, json, hashlib; sys.path.insert(0, "limit")
from pathlib import Path
import numpy as np
how, D, *rest = sys.argv[1:]; D = Path(D); D.mkdir(exist_ok=True, parents=True); CELLS = [("awgn", -12), ("disturbed", -12), ("awgn", 0), ("disturbed", 0)]; SEEDS = range(9100, 9110)
if how == "read":
    from referee import mods2 as mods                                # the only things this process has: the modem and the files of samples
    m = getattr(mods, rest[0])(128); key = json.load(open(D / "names.json")); out = open(D / f"read_{rest[0]}.jsonl", "w")
    for n in key:
        r = m.receive(np.load(D / f"{rest[0]}_{n}.npy")); out.write(json.dumps(dict(n=n, airtime=r and r[1], body=r and hashlib.sha1(r[0]).hexdigest())) + "\n"); out.flush()
else:
    from referee import mods2 as mods; import bench
    out = {}
    for name in ("final",):
        i = 0
        for ch, snr in CELLS:
            for seed in SEEDS:
                if how == "write":
                    m = bench.built("referee.mods2:" + name, 128); msg, path, noise = (np.random.default_rng([seed, k]) for k in range(3)); body = msg.bytes(128); x = m.send(body); x = x / abs(x).max(); d, H = bench.draw(ch, path)
                    y = np.r_[np.zeros(2000), bench.through(x, d, H), np.zeros(400)]; y = y + noise.normal(size=(len(y), 2)) @ [1, 1j] * np.sqrt(8000 / 3000 / 10 ** (snr / 10) / 2); np.save(D / f"{name}_{i}.npy", y); out[i] = hashlib.sha1(body).hexdigest()
                else: t = bench.trial(("referee.mods2:" + name, ch, snr, seed, None, 128, True)); print(json.dumps(dict(modem=name, n=i, channel=ch, snr=snr, seed=seed, airtime=t["airtime"], read=t["read"], false_claim=t["false_claim"])), flush=True)
                i += 1
    if how == "write": json.dump(list(out), open(D / "names.json", "w")); json.dump(out, open(D / "truth.json", "w"))
