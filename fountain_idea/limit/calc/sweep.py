"""Constant-power family: every (phases, index, pulse, length), symbol rate set so the wider of the two 26 dB readings is exactly 500 Hz.
Appends one JSON line per shape to cpm_sweep.jsonl. Usage: sweep.py [part of parts], e.g. `sweep.py 0 1`."""
import sys, json, time
import numpy as np
from math import gcd
import engine as E
H = {2: ((1, 4), (1, 3), (1, 2)), 4: ((1, 8), (1, 6), (1, 5), (1, 4), (1, 3), (3, 8)), 8: ((1, 16), (1, 12), (1, 10), (1, 8), (1, 6), (3, 16)), 16: ((1, 32), (1, 24), (1, 20), (1, 16), (1, 12))}
PULSES = (("rec", 1, 0), ("hs", 1, 0), ("rc", 1, 0), ("rec", 2, 0), ("hs", 2, 0), ("rc", 2, 0), ("rec", 3, 0), ("hs", 3, 0), ("rc", 3, 0), ("gauss", 3, .5), ("gauss", 3, .3))
jobs = [(M, Kh, P, kind, L, bt) for M in H for Kh, P in H[M] for kind, L, bt in PULSES]
size = lambda j: j[2] * j[0] // gcd(j[2], j[0]) * j[0] ** j[4]
jobs.sort(key=size); part, parts = (int(sys.argv[1]), int(sys.argv[2])) if len(sys.argv) > 2 else (0, 1); out = open("cpm_sweep.jsonl", "a")
for j in jobs[part::parts]:
    M, Kh, P, kind, L, bt = j; t = time.time(); sz = size(j); post = sz <= 70000; n = 6000 if sz <= 9000 else 2500
    c = E.cpm_candidate(M, Kh, P, kind, L, bt=bt or .3); Rs, r = E.cpm_rates(c, None, n, post=post)
    name = f"{M}ph h={Kh}/{P} {L}{kind}" + (f"{bt}" if bt else "")
    out.write(json.dumps(dict(name=name, M=M, Kh=Kh, P=P, kind=kind, L=L, bt=bt, wd=c["wd"], wt=c["wt"], w99=c["w99"], Rs=Rs, papr=c["papr"], n=n, rates=r.tolist())) + "\n"); out.flush()
    print(f"{name:26} Rs {Rs:6.1f}  widths/Rs {c['wd']:.3f} {c['wt']:.3f}  bit/s whole " + " ".join(f"{v * Rs:5.0f}" for v in r[:, 1]) + f"  +-{r[1, 6] * Rs:.1f} at -15   {time.time() - t:.0f} s", flush=True)
