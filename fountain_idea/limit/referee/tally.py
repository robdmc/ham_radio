"""Tables from out/*.jsonl. An unread trial counts as the 40 s the sender lasts."""
import json, collections; from pathlib import Path; import math
R = lambda n: [json.loads(l) for l in open(f"limit/referee/out/{n}.jsonl")] if Path(f"limit/referee/out/{n}.jsonl").exists() else []
mean = lambda v: sum(v) / len(v)
def change(a, b):                                           # change of mean airtime a against b, paired, with the standard error of the ratio
    n = len(a); r = mean(a) / mean(b); e = [x - r * y for x, y in zip(a, b)]; se = math.sqrt(sum(v * v for v in e) / max(n - 1, 1) / n) / mean(b); return f"{100 * (r - 1):+5.1f}% ±{100 * se:.1f} ({sum(x < y - 1e-9 for x, y in zip(a, b))}/{sum(x > y + 1e-9 for x, y in zip(a, b))})"
print("== false reads")
for k in ("noise", "stops", "other"):
    for m in ("claimed", "today"):
        q = [r for r in R("false") if r["kind"] == k and r["modem"] == m]
        if q: print(f"{k:6s} {m:8s} trials {len(q)}, noise s {sum(r['secs'] for r in q)}, bodies returned {sum(r['read'] for r in q)}, wrong {sum(r['read'] and not r['right'] for r in q)}, tries/trial {mean([r['tries'] for r in q]):.1f}, checks/trial {mean([r['checks'] for r in q]):.1f}, distinct {sum(r['distinct'] for r in q)}, last 8 bits agree {sum(r['low8'] for r in q)}, first 8 {sum(r['top8'] for r in q)} (chance {sum(r['distinct'] for r in q) / 256:.1f}), last 12 {sum(r['low12'] for r in q)} (chance {sum(r['distinct'] for r in q) / 4096:.2f}), work {mean([r['work'] for r in q]):.1f} s")
F = {(r["modem"], r["channel"], r["snr"], r["seed"]): r for r in R("fresh")}; cells = list(dict.fromkeys(k[1:3] for k in F))
print("== fresh seeds")
for c in cells:
    S = [s for s in range(9000, 9040) if all((m, *c, s) in F for m in ("claimed", "patient", "today"))]
    if len(S) < 2: continue
    A = {m: [F[m, *c, s]["airtime"] for s in S] for m in ("claimed", "patient", "today")}; W = {m: sum(F[m, *c, s]["wrong"] for s in S) for m in A}; U = {m: sum(F[m, *c, s]["read"] for s in S) for m in A}
    print(f"{c[0]:9s} {c[1]:4d} dB n {len(S)}: claimed {mean(A['claimed']):6.2f} s = {1024 / mean(A['claimed']):4.0f} bit/s, 8hs2 {mean(A['today']):6.2f} = {1024 / mean(A['today']):4.0f}, patient {mean(A['patient']):6.2f}; against 8hs2 {change(A['claimed'], A['today'])}, against patient {change(A['claimed'], A['patient'])}; read {U}, wrong {W}, work {mean([F['claimed', *c, s]['work'] for s in S]):.1f}/{mean([F['today', *c, s]['work'] for s in S]):.1f}")
print("== off-centre: change of each modem against itself on centre, then claimed against patient on and off centre")
O = {}
for r in R("off"): O[json.dumps({k: r[k] for k in ("hz", "ms", "drift") if k in r}), r["modem"], r["channel"], r["snr"], r["seed"]] = r
for w in dict.fromkeys(k[0] for k in O):
    for c in (("awgn", -12), ("awgn", -6), ("disturbed", -12), ("disturbed", -6)):
        S = [s for s in range(9000, 9040) if all((w, m, *c, s) in O and (m, *c, s) in F for m in ("claimed", "patient"))]
        if len(S) < 2: continue
        a, b = ([O[w, m, *c, s]["airtime"] for s in S] for m in ("claimed", "patient")); a0, b0 = ([F[m, *c, s]["airtime"] for s in S] for m in ("claimed", "patient")); print(f"{w:22s} {c[0]:9s} {c[1]:4d} n {len(S)}: claimed {change(a, a0)}, patient {change(b, b0)}; claimed v patient: centre {change(a0, b0)}, off {change(a, b)}; unread {sum(not O[w, 'claimed', *c, s]['read'] for s in S)}/{sum(not O[w, 'patient', *c, s]['read'] for s in S)}, wrong {sum(O[w, m, *c, s]['wrong'] for s in S for m in ('claimed', 'patient'))}")
print("== other sizes (white noise)")
Z = {(r["size"], r["snr"], r["modem"], r["seed"]): r for r in R("size")}
for z, s in ((32, -12), (32, -6), (512, -6), (512, 0)):
    S = [i for i in range(9000, 9040) if all((z, s, m, i) in Z for m in ("claimed", "patient"))]
    if len(S) > 1: a, b = ([Z[z, s, m, i]["airtime"] for i in S] for m in ("claimed", "patient")); print(f"{z} bytes {s} dB n {len(S)}: claimed {mean(a):.2f} s, patient {mean(b):.2f} s, {change(a, b)}; read {sum(Z[z, s, 'claimed', i]['read'] for i in S)}/{sum(Z[z, s, 'patient', i]['read'] for i in S)}, wrong {sum(Z[z, s, m, i]['wrong'] for m in ('claimed', 'patient') for i in S)}")
    T = [i for i in S if (z, s, "scaled", i) in Z]
    if len(T) > 1: a, b, c = ([Z[z, s, m, i]["airtime"] for i in T] for m in ("scaled", "patient", "claimed")); print(f"   turn scaled with size, n {len(T)}: {mean(a):.2f} s, against patient {change(a, b)}, against claimed {change(a, c)}")
