"""The serious candidates again, on fresh data and noise (seed 11; the sweeps used seed 0) and longer runs. Appends to final.jsonl.
Usage: final.py name-substring ...   (names as in cpm_sweep.jsonl / filt.jsonl; 'today' = 8 phases at exactly 266.67 symbols/s)"""
import sys, json, time
import numpy as np
from scipy.signal import firwin
import engine as E
specs = {}
for f in ("cpm_sweep.jsonl", "filt.jsonl"):
    for l in open(f): d = json.loads(l); specs[d["name"]] = d
out = open("final.jsonl", "a")
for want in sys.argv[1:]:
    t = time.time(); today = want == "today"; d = specs["8ph h=1/8 2hs" if today else want]; e = d.get("e", 0); fir = firwin(e * E.N + 1, d["fc"], fs=E.N) if e else None; sz = d["P"] * d["M"] ** (d["L"] + e)
    n = 100000 if sz <= 600 else 30000 if sz <= 9000 else 8000
    c = E.cpm_candidate(d["M"], d["Kh"], d["P"], d["kind"], d["L"], bt=d.get("bt") or .3, fir=fir, extra=e, nw=max(120000, n + 10), seed=11); Rs, r = E.cpm_rates(c, 8000 / 30 if today else None, n, seed=11)
    name = "today: 8ph h=1/8 2hs at 266.67/s" if today else want
    out.write(json.dumps(dict(name=name, wd=c["wd"], wt=c["wt"], w99=c["w99"], Rs=Rs, papr=c["papr"], n=n, rates=r.tolist())) + "\n"); out.flush()
    print(f"{name:44} Rs {Rs:6.1f} n {n} peak/mean {c['papr']:.2f} dB widths {c['wd'] * Rs:.0f}/{c['wt'] * Rs:.0f} Hz ({time.time() - t:.0f} s)\n   whole " + " ".join(f"{v * Rs:6.1f}" for v in r[:, 1]) + "\n   +-    " + " ".join(f"{v * Rs:6.1f}" for v in r[:, 6])
          + "\n   bits  " + " ".join(f"{v * Rs:6.1f}" for v in np.fmax(r[:, 3], r[:, 5])) + "\n   sym   " + " ".join(f"{v * Rs:6.1f}" for v in np.fmax(r[:, 2], r[:, 4])), flush=True)
