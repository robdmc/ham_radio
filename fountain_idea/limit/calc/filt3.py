"""Filtered constant-power shapes, third pass: the larger index and the longer pulses of the constant-power sweep, each through a 2-symbol filter."""
import sys, json, time
import numpy as np
from scipy.signal import firwin
import engine as E
jobs = [((4, 3, 8, "gauss", 3), 2, fc) for fc in (.3, .45)] + [((4, 1, 3, "hs", 2), 2, fc) for fc in (.3, .45)] + [((4, 1, 4, "gauss", 3), 2, fc) for fc in (.3, .45)] + [((2, 1, 2, "rc", 3), 2, fc) for fc in (.3, .45)] + \
       [((8, 1, 6, "hs", 2), 2, fc) for fc in (.3, .45)] + [((8, 3, 16, "hs", 2), 2, .35)]
out = open("filt.jsonl", "a")
for (M, Kh, P, kind, L), e, fc in jobs:
    t = time.time(); fir = firwin(e * E.N + 1, fc, fs=E.N); sz = P * M ** (L + e)
    c = E.cpm_candidate(M, Kh, P, kind, L, fir=fir, extra=e); Rs, r = E.cpm_rates(c, None, 6000 if sz <= 9000 else 2500, post=sz <= 40000)
    name = f"{M}ph h={Kh}/{P} {L}{kind} + filter {e} sym, cut {fc}"
    out.write(json.dumps(dict(name=name, M=M, Kh=Kh, P=P, kind=kind, L=L, e=e, fc=fc, wd=c["wd"], wt=c["wt"], w99=c["w99"], Rs=Rs, papr=c["papr"], rates=r.tolist())) + "\n"); out.flush()
    print(f"{name:44} Rs {Rs:6.1f}  peak/mean {c['papr']:.2f} dB  widths/Rs {c['wd']:.3f} {c['wt']:.3f}  bit/s whole " + " ".join(f"{v * Rs:5.0f}" for v in r[:, 1]) + f"   {time.time() - t:.0f} s", flush=True)
