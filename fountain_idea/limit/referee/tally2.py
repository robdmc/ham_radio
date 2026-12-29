"""Round 2: tables from out/*2.jsonl, with the 8hs2 and patient trials of round 1 on the same seeds."""
import json, contextlib, io
from pathlib import Path
with contextlib.redirect_stdout(io.StringIO()): exec(open("limit/referee/tally.py").read())      # R, mean, change
for k in ("noise", "stops", "other"):
    q = [r for r in R("false2") if r["kind"] == k]
    if q: print(f"{k}: trials {len(q)}, noise s {sum(r['secs'] for r in q)}, bodies {sum(r['read'] for r in q)}, tries/trial {mean([r['tries'] for r in q]):.1f}, decoder runs/trial {mean([r['decodes'] for r in q]):.1f}, all code checks held {sum(r['all_checks_hold'] for r in q)}, checksum compared {sum(r['checks'] for r in q)}, work {mean([r['work'] for r in q]):.1f} s, 8hs2 checksums/trial {mean([r['checks'] for r in R('false') if r['kind'] == k and r['modem'] == 'today']):.1f}")
if Path("limit/referee/out/leak2_bench.jsonl").exists():
    B = R("leak2_bench"); L = {r["n"]: r for r in R("leak2_read")}; P = {r["n"]: r for r in R("leak_bench") if r["modem"] == "patient"}; T = json.load(open("/private/tmp/claude-501/s/764049409782/scratchpad/leak2/truth.json"))
    for c in dict.fromkeys((b["channel"], b["snr"]) for b in B):
        q = [b for b in B if (b["channel"], b["snr"]) == c]; print("leak", *c, len(q), "right", sum(L[b["n"]]["body"] == T[str(b["n"])] for b in q), "bench read", sum(b["read"] for b in q), "false claims", sum(b["false_claim"] for b in q), "same airtime", sum(abs((L[b["n"]]["airtime"] or 0) - b["airtime"]) < 1e-9 for b in q), "against patient", change([b["airtime"] for b in q], [P[b["n"]]["airtime"] for b in q]), [(b["seed"], b["airtime"], L[b["n"]]["airtime"]) for b in q if abs((L[b["n"]]["airtime"] or 0) - b["airtime"]) > 1e-9])
w = lambda r: (r.get("hz", 0), r.get("ms", 0), r.get("drift", 0)); A = {(w(r), r["channel"], r["snr"], r["seed"]): r for r in R("off2")}; Z = {(w(r), r["channel"], r["snr"], r["seed"]): r for r in R("off") + R("fresh") if r["modem"] == "patient"}
for x in dict.fromkeys(k[0] for k in A):
    for c in (("awgn", -12), ("awgn", -6), ("disturbed", -12), ("disturbed", -6)):
        S = [s for s in range(9000, 9040) if (x, *c, s) in A and ((0, 0, 0), *c, s) in A]
        if len(S) < 2: continue
        g = lambda D, y: [D[y, *c, s]["airtime"] for s in S]; print(x, *c, "n", len(S), f"final {mean(g(A, x)):.2f} patient {mean(g(Z, x)):.2f}", "final v patient", change(g(A, x), g(Z, x)), "| v itself on centre: final", change(g(A, x), g(A, (0, 0, 0))), "patient", change(g(Z, x), g(Z, (0, 0, 0))), "unread", sum(not A[x, *c, s]["read"] for s in S), "wrong", sum(A[x, *c, s]["wrong"] for s in S))
A = {(r["size"], r["snr"], r["modem"], r["seed"]): r for r in R("size") + R("size2")}
for z, s in ((32, -12), (32, -6), (32, 0), (512, 0), (512, -6), (512, -12)):
    S = [i for i in range(9000, 9008) if all((z, s, m, i) in A for m in ("mended", "patient"))]
    if len(S) > 1: a, b = ([A[z, s, m, i]["airtime"] for i in S] for m in ("mended", "patient")); print(z, "bytes", s, "dB n", len(S), f"new {mean(a):.2f} s patient {mean(b):.2f} s", change(a, b), "read", sum(A[z, s, "mended", i]["read"] for i in S), sum(A[z, s, "patient", i]["read"] for i in S), "wrong", sum(A[z, s, m, i]["wrong"] for i in S for m in ("mended", "patient")), f"work {mean([A[z, s, 'mended', i]['work'] for i in S]):.0f}")
