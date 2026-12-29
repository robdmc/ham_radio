"""Third pass: still longer pulses at the usual index (the trend of pass two), and 16 phases with 3-symbol pulses. Appends to cpm_sweep.jsonl."""
import sys, json, time
import numpy as np
from math import gcd
import engine as E
jobs = [(2, 1, 2, "rc", 6, 0), (2, 1, 2, "hs", 5, 0), (4, 1, 4, "hs", 5, 0), (4, 1, 4, "rc", 6, 0), (4, 1, 4, "hs", 6, 0), (4, 1, 4, "rc", 7, 0), (8, 1, 8, "hs", 4, 0), (8, 1, 10, "rc", 4, 0), (8, 1, 12, "rc", 4, 0), (16, 1, 16, "rc", 3, 0), (16, 1, 16, "hs", 3, 0), (16, 1, 24, "rc", 3, 0), (8, 1, 8, "rc", 5, 0), (8, 1, 8, "hs", 5, 0)]
out = open("cpm_sweep.jsonl", "a")
for j in jobs:
    M, Kh, P, kind, L, bt = j; t = time.time(); sz = P * M // gcd(P, M) * M ** L; post = sz <= 70000; n = 6000 if sz <= 9000 else 2500 if sz <= 140000 else 1500; name = f"{M}ph h={Kh}/{P} {L}{kind}" + (f"{bt}" if bt else "")
    c = E.cpm_candidate(M, Kh, P, kind, L, bt=bt or .3); Rs, r = E.cpm_rates(c, None, n, post=post)
    out.write(json.dumps(dict(name=name, M=M, Kh=Kh, P=P, kind=kind, L=L, bt=bt, wd=c["wd"], wt=c["wt"], w99=c["w99"], Rs=Rs, papr=c["papr"], n=n, rates=r.tolist())) + "\n"); out.flush()
    print(f"{name:26} Rs {Rs:6.1f}  widths/Rs {c['wd']:.3f} {c['wt']:.3f}  bit/s whole " + " ".join(f"{v * Rs:5.0f}" for v in r[:, 1]) + f"  +-{r[1, 6] * Rs:.1f} at -15   {time.time() - t:.0f} s", flush=True)
