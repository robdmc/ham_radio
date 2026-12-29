"""Read the sweeps and print: the best shape at each strength (as a whole, and one bit at a time), by family."""
import json, sys
import numpy as np
from engine import SNRS, shannon
snr = np.array(SNRS); sh = shannon(snr); rows = []
for f, fam in (("cpm_sweep.jsonl", "constant"), ("filt.jsonl", "filtered")):
    try:
        for l in open(f):
            d = json.loads(l); r = np.array(d["rates"]); bits = np.nanmax(np.c_[r[:, 3], r[:, 5]], 1) if np.isfinite(r[:, 3]).all() else np.full(len(r), np.nan)
            rows.append(dict(name=d["name"], fam=fam, Rs=d["Rs"], papr=d["papr"], wd=d["wd"] * d["Rs"], wt=d["wt"] * d["Rs"], whole=r[:, 1] * d["Rs"], bits=bits * d["Rs"], sym=np.nanmax(np.c_[r[:, 2], r[:, 4]], 1) * d["Rs"]))
    except FileNotFoundError: pass
try:
    for d in json.load(open("linear.json")): rows.append(dict(name=f"{d['name']}, roll-off {d['alpha']}", fam="linear", Rs=d["Rs"], papr=d["papr"], wd=d["wd"] * d["Rs"], wt=d["wt"] * d["Rs"], whole=np.array(d["whole"]), bits=np.array(d["bits"]), sym=np.array(d["whole"])))
except FileNotFoundError: pass
top = int(sys.argv[1]) if len(sys.argv) > 1 else 4
for key in ("whole", "bits"):
    for fam in ("constant", "filtered", "linear", "all"):
        R = [r for r in rows if fam in (r["fam"], "all")]
        if not R: continue
        print(f"\n== best by '{key}', family {fam} ({len(R)} shapes) ==")
        for i, s in enumerate(SNRS):
            o = sorted(R, key=lambda r: -np.nan_to_num(r[key][i]))[:top]; print(f"{s:4} dB  Shannon {sh[i]:5.0f} | " + " | ".join(f"{r[key][i]:5.0f} {r['name']} ({r['Rs']:.0f}/s)" for r in o))
