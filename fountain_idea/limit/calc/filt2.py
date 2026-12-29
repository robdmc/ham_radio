"""Filtered constant-power shapes, second pass: tighter cut-offs and a 3-symbol filter. Appends to filt.jsonl."""
import sys, json, time
import numpy as np
from scipy.signal import firwin
import engine as E
jobs = [((8, 1, 8, "hs", 2), 2, fc) for fc in (.25, .35)] + [((4, 1, 4, "hs", 2), 2, fc) for fc in (.25, .35)] + [((8, 1, 8, "rec", 1), 2, fc) for fc in (.25, .35)] + [((2, 1, 2, "hs", 2), 2, fc) for fc in (.25, .35)] + \
       [((4, 1, 4, "hs", 2), 3, fc) for fc in (.3, .4, .5)] + [((8, 1, 8, "rec", 1), 3, fc) for fc in (.3, .4, .5)] + [((2, 1, 2, "hs", 2), 3, fc) for fc in (.3, .4, .5)] + [((4, 1, 4, "rec", 1), 3, fc) for fc in (.3, .4, .5)] + \
       [((16, 1, 16, "rec", 1), 2, fc) for fc in (.35, .45)] + [((16, 1, 16, "hs", 2), 1, .45)]
part, parts = (int(sys.argv[1]), int(sys.argv[2])) if len(sys.argv) > 2 else (0, 1); out = open("filt.jsonl", "a")
for (M, Kh, P, kind, L), e, fc in jobs[part::parts]:
    t = time.time(); fir = firwin(e * E.N + 1, fc, fs=E.N); sz = P * M ** (L + e)
    c = E.cpm_candidate(M, Kh, P, kind, L, fir=fir, extra=e); Rs, r = E.cpm_rates(c, None, 6000 if sz <= 9000 else 2500)
    name = f"{M}ph h={Kh}/{P} {L}{kind} + filter {e} sym, cut {fc}"
    out.write(json.dumps(dict(name=name, M=M, Kh=Kh, P=P, kind=kind, L=L, e=e, fc=fc, wd=c["wd"], wt=c["wt"], w99=c["w99"], Rs=Rs, papr=c["papr"], rates=r.tolist())) + "\n"); out.flush()
    print(f"{name:44} Rs {Rs:6.1f}  peak/mean {c['papr']:.2f} dB  widths/Rs {c['wd']:.3f} {c['wt']:.3f}  bit/s whole " + " ".join(f"{v * Rs:5.0f}" for v in r[:, 1]) + f"   {time.time() - t:.0f} s", flush=True)
