"""Why one fresh-process read came a try later: the same samples in one process, starting at 0 s and at the bench's start, with the tries that were run."""
import sys, json; sys.path.insert(0, "limit"); import numpy as np, bench; from referee import mods
D = sys.argv[1]; B = [json.loads(l) for l in open("limit/referee/out/leak_bench.jsonl")]; R = {r["n"]: r for r in map(json.loads, open(D + "/read_claimed.jsonl"))}
for b in B:
    if b["modem"] != "claimed" or abs(b["airtime"] - R[b["n"]]["airtime"]) < 1e-9: continue
    y = np.load(f"{D}/claimed_{b['n']}.npy"); limit = bench.limit_airtime(*bench.draw(b["channel"], np.random.default_rng([b["seed"], 1])), b["snr"], 1024); print(b, "Shannon airtime", round(limit, 3))
    for label, since, skip in (("from 0", 0, 4.), ("from Shannon", limit, 4.), ("from 0, skip off", 0, 0.)):
        m = mods.claimed(128); m.skip = skip; log = []; keep = m.attempt
        def attempt(z, n): r = keep(z, n); log.append((round(m.when(n) / 8000, 2), len(m.trace), round(m.trace[-1][0], 2))); return r
        m.attempt = attempt; r = m.receive(y, since); print(" ", label, "read at", r[1], "tries (s, passes, share heard):", log)
