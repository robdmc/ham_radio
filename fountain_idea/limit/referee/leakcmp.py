import json, sys; D = sys.argv[1]; truth = json.load(open(D + "/truth.json")); B = [json.loads(l) for l in open("limit/referee/out/leak_bench.jsonl")]; R = {(n, str(r["n"])): r for n in ("claimed", "patient") for r in map(json.loads, open(f"{D}/read_{n}.jsonl"))}
for n in ("claimed", "patient"):
    for c in dict.fromkeys((b["channel"], b["snr"]) for b in B):
        p = [(b["airtime"], R[n, str(b["n"])]["airtime"], R[n, str(b["n"])]["body"] == truth[str(b["n"])], b["read"]) for b in B if b["modem"] == n and (b["channel"], b["snr"]) == c]; print(n, *c, "same airtime", sum(q[1] is not None and abs(q[0] - q[1]) < 1e-9 for q in p), "of", len(p), "right body", sum(q[2] for q in p), "bench read", sum(q[3] for q in p), "different:", [q[:2] for q in p if q[1] is None or abs(q[0] - q[1]) > 1e-9])
