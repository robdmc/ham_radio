"""The integrator's `final` with its path fit, noise estimate and echo removal given the TRUE symbols (the search and decoder are not): the kind ceiling for any path fix
(budget, 23:17: 2-6% kinder than the true path itself). Same messages, paths, noise and starting airtime as limit/bench.py makes for each seed; written in bench's format.
usage: truesym.py CHANNEL SNR TRIALS [SEED0=2000] [OUT=limit/iterate/out/truesym.jsonl]"""
import sys, json, time, numpy as np
sys.path.insert(0, "/Users/rob/rob/repos/ham_radio/fountain_idea/limit"); sys.path.insert(0, "/Users/rob/rob/repos/ham_radio/fountain_idea/explore")
import bench, path
channel, snr, trials = sys.argv[1], float(sys.argv[2]), int(sys.argv[3]); seed0 = 2000; out = "/Users/rob/rob/repos/ham_radio/fountain_idea/limit/iterate/out/" + ("truesym.jsonl" if "weak" in sys.argv else "truesym4.jsonl")
m = (path.genie_weak if "weak" in sys.argv else path.genie)(128); each = []
for seed in range(seed0, seed0 + trials):
    msg, pth, noise = (np.random.default_rng([seed, k]) for k in range(3)); body = msg.bytes(128); x = np.asarray(m.send(body)); x = x / np.sqrt(np.max(abs(x) ** 2)); d, H = bench.draw(channel, pth); limit = bench.limit_airtime(d, H, snr, 1024)
    y = np.r_[np.zeros(bench.LEAD), bench.through(x, d, H), np.zeros(bench.TAIL)]; y = y + noise.normal(size=(len(y), 2)) @ [1, 1j] * np.sqrt(bench.FS / 3000 / 10 ** (snr / 10) / 2)
    m.truth = m.symbols(body); t0 = time.time(); r = m.receive(y, limit); ok = bool(r) and r[0] == body; each.append(dict(seed=seed, airtime=float(r[1]) if ok else len(x) / 8000, read=ok, wrong=bool(r) and not ok, false_claim=False, limit=limit, work=time.time() - t0))
a = np.array([e["airtime"] for e in each]); rec = dict(modem="iterate.path:genie_weak" if "weak" in sys.argv else "iterate.path:genie", channel=channel, snr=snr, trials=trials, seed0=seed0, size=128, read=sum(e["read"] for e in each), mean=float(a.mean()), each=each)
open(out, "a").write(json.dumps(rec) + "\n"); print(f"true symbols for the fit, {channel} {snr:g} dB: read {rec['read']}/{trials}, airtime {a.mean():.2f} s, {1024 / a.mean():.0f} bit/s", flush=True)
