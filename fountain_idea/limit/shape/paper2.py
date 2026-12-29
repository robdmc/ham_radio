"""Round 5, on paper, second pass: Gaussian pulses over 4 and 6 symbols at the usual step, read by a 512-history search whose two symbols sit
in the middle of the pulse. Usage: paper2.py"""
import sys, json
import numpy as np
sys.path[:0] = ["../calc", "../dense"]
import engine as E
import reduced
SN = (-12, -6, 0, 6); out = open("paper.jsonl", "a")
today = E.cpm_candidate(8, 1, 8, "hs", 2, seed=21); r0, _ = reduced.rates(today, 2, 0, 8000 / 30, 40000, seed=9, snrs=SN, post=False); print("today:                                  " + " ".join(f"{v:6.0f}" for v in r0[:, 1]), flush=True)
for bt, L in ((.2, 4), (.22, 4), (.25, 4), (.28, 4), (.3, 4), (.35, 4), (.2, 6), (.25, 6), (.3, 6)):
    c = E.cpm_candidate(8, 1, 8, "gauss", L, bt=bt, seed=21); Rs = 500 / max(c["wd"], c["wt"]); new = (L - 2) // 2; r, miss = reduced.rates(c, 2, new, Rs, 20000, seed=9, snrs=SN, post=False)
    print(f"Gaussian {bt} x{L}: {Rs:5.1f}/s ({8000 / Rs:.1f} samples), 512 histories in the middle (misses {10 * np.log10(miss):5.1f} dB): " + " ".join(f"{v:6.0f}" for v in r[:, 1]) + "   % " + " ".join(f"{100 * (v / w - 1):+5.1f}" for v, w in zip(r[:, 1], r0[:, 1])), flush=True)
    out.write(json.dumps(dict(name=f"8 phases, step 1/8, Gaussian {bt} x{L}", Rs=Rs, hist=512, Kp=2, new=new, miss=miss, rates=r.tolist(), today=r0.tolist())) + "\n")
