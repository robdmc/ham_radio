"""Second pass over the constant-power family, where the first pointed: larger index with longer, smoother pulses (flatter spectrum),
and two phases with other pulses. Appends to cpm_sweep.jsonl (names do not collide with the first pass). Usage: sweep2.py [part parts]"""
import sys, json, time
import numpy as np
from math import gcd
import engine as E
H = {2: ((1, 2), (3, 5), (2, 3), (3, 4)), 4: ((1, 4), (3, 8), (5, 12), (1, 2), (5, 8)), 8: ((1, 8), (3, 16), (1, 4), (5, 16), (3, 8)), 16: ((3, 32), (1, 8), (3, 16))}
PULSES = {2: (("rc", 4, 0), ("hs", 4, 0), ("gauss", 4, .3), ("gauss", 4, .25), ("gauss", 4, .2), ("gauss", 2, .5), ("gauss", 2, .3), ("gauss", 3, .4), ("gauss", 5, .2), ("rc", 5, 0)),
          4: (("rc", 4, 0), ("hs", 4, 0), ("gauss", 4, .3), ("gauss", 4, .25), ("gauss", 4, .2), ("gauss", 3, .25), ("gauss", 5, .2), ("rc", 5, 0)),
          8: (("rc", 4, 0), ("gauss", 4, .3), ("gauss", 4, .25), ("gauss", 3, .25), ("gauss", 3, .4)), 16: (("rc", 3, 0), ("gauss", 3, .3), ("hs", 2, 0))}
have = set()
try: have = {json.loads(l)["name"] for l in open("cpm_sweep.jsonl")}
except FileNotFoundError: pass
jobs = [(M, Kh, P, kind, L, bt) for M in H for Kh, P in H[M] for kind, L, bt in PULSES[M]] + [(M, Kh, P, kind, L, bt) for M in (2, 4, 8) for Kh, P in H[M] for kind, L, bt in (("hs", 2, 0), ("hs", 3, 0), ("rc", 3, 0), ("gauss", 3, .3))]
size = lambda j: j[2] * j[0] // gcd(j[2], j[0]) * j[0] ** j[4]
jobs.sort(key=size); part, parts = (int(sys.argv[1]), int(sys.argv[2])) if len(sys.argv) > 2 else (0, 1); out = open("cpm_sweep.jsonl", "a")
for j in jobs[part::parts]:
    M, Kh, P, kind, L, bt = j; t = time.time(); sz = size(j); post = sz <= 70000; n = 6000 if sz <= 9000 else 2500; name = f"{M}ph h={Kh}/{P} {L}{kind}" + (f"{bt}" if bt else "")
    if name in have or P * M ** L > 140000: continue
    have.add(name); c = E.cpm_candidate(M, Kh, P, kind, L, bt=bt or .3); Rs, r = E.cpm_rates(c, None, n, post=post)
    out.write(json.dumps(dict(name=name, M=M, Kh=Kh, P=P, kind=kind, L=L, bt=bt, wd=c["wd"], wt=c["wt"], w99=c["w99"], Rs=Rs, papr=c["papr"], n=n, rates=r.tolist())) + "\n"); out.flush()
    print(f"{name:26} Rs {Rs:6.1f}  widths/Rs {c['wd']:.3f} {c['wt']:.3f}  bit/s whole " + " ".join(f"{v * Rs:5.0f}" for v in r[:, 1]) + f"  +-{r[1, 6] * Rs:.1f} at -15   {time.time() - t:.0f} s", flush=True)
