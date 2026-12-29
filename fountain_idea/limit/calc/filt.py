"""Constant-power shapes passed through a short low-pass filter: a little ripple in the power for a narrower skirt, so a faster symbol rate.
The filter (Hamming-windowed, `e` symbols long, cut-off fc in symbol rates) adds e symbols of memory; the forward sum carries it exactly.
Peak power 1 after the filter (the ripple is paid in full). Appends to filt.jsonl. Usage: filt.py [part parts]"""
import sys, json, time
import numpy as np
from scipy.signal import firwin
import engine as E
BASES = ((4, 1, 4, "rec", 1), (8, 1, 8, "rec", 1), (4, 1, 4, "hs", 2), (2, 1, 2, "hs", 2), (8, 1, 8, "hs", 2), (4, 1, 8, "rec", 2), (8, 1, 16, "hs", 2))
jobs = [(b, e, fc) for e in (1, 2) for b in BASES for fc in (.45, .55, .65, .8)]; jobs.sort(key=lambda j: j[0][2] * j[0][0] ** (j[0][4] + j[1]))
part, parts = (int(sys.argv[1]), int(sys.argv[2])) if len(sys.argv) > 2 else (0, 1); out = open("filt.jsonl", "a")
for (M, Kh, P, kind, L), e, fc in jobs[part::parts]:
    t = time.time(); fir = firwin(e * E.N + 1, fc, fs=E.N); sz = P * M ** (L + e)
    if sz > 70000: continue
    c = E.cpm_candidate(M, Kh, P, kind, L, fir=fir, extra=e); Rs, r = E.cpm_rates(c, None, 6000 if sz <= 9000 else 2500)
    name = f"{M}ph h={Kh}/{P} {L}{kind} + filter {e} sym, cut {fc}"
    out.write(json.dumps(dict(name=name, M=M, Kh=Kh, P=P, kind=kind, L=L, e=e, fc=fc, wd=c["wd"], wt=c["wt"], w99=c["w99"], Rs=Rs, papr=c["papr"], rates=r.tolist())) + "\n"); out.flush()
    print(f"{name:44} Rs {Rs:6.1f}  peak/mean {c['papr']:.2f} dB  widths/Rs {c['wd']:.3f} {c['wt']:.3f}  bit/s whole " + " ".join(f"{v * Rs:5.0f}" for v in r[:, 1]) + f"   {time.time() - t:.0f} s", flush=True)
