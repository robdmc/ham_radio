"""Round 5, on paper: constant-power shapes for a receiver that reads the signal as a whole. What each carries (bit/s, as a whole) through the
exact search and through smaller ones, at -12, -6, 0, +6 dB, beside today's 8 phases. Engine: limit/calc/engine.py; reduced searches as in
limit/dense/reduced.py (symbols left out are averaged over in the table, what that misses counts as noise).
Shapes are (phases, step as Kh/P turns, pulse, length, Gaussian BT). Usage: paper.py [symbols]"""
import sys, json, time
import numpy as np
sys.path[:0] = ["../calc", "../dense"]
import engine as E
import reduced
SN = (-12, -6, 0, 6)
if __name__ == "__main__":
    nsym = int(sys.argv[1]) if len(sys.argv) > 1 else 20000; out = open("paper.jsonl", "a")
    today = E.cpm_candidate(8, 1, 8, "hs", 2, seed=21); r0, _ = reduced.rates(today, 2, 0, 8000 / 30, 40000, seed=9, snrs=SN, post=False); print("today, 8 phases half sine x2, 266.67/s, 512 histories:        " + " ".join(f"{v:6.0f}" for v in r0[:, 1]), flush=True)
    shapes = [("8 phases, step 1/8, Gaussian 0.3 x3", (8, 1, 8, "gauss", 3, .3), ((3, 0), (2, 0), (2, 1))), ("8 phases, step 1/8, raised cosine x3", (8, 1, 8, "rc", 3, .3), ((3, 0), (2, 0), (2, 1))),
              ("8 phases, step 1/8, half sine x3", (8, 1, 8, "hs", 3, .3), ((3, 0), (2, 1))), ("8 phases, step 1/8, Gaussian 0.5 x3", (8, 1, 8, "gauss", 3, .5), ((3, 0), (2, 1))),
              ("8 phases, step 1/8, raised cosine x4", (8, 1, 8, "rc", 4, .3), ((3, 0), (3, 1), (2, 1))), ("8 phases, step 1/8, Gaussian 0.25 x4", (8, 1, 8, "gauss", 4, .25), ((3, 0), (3, 1), (2, 1))),
              ("8 phases, step 5/32, Gaussian 0.3 x3", (8, 5, 32, "gauss", 3, .3), ((2, 0), (2, 1))), ("8 phases, step 1/6, Gaussian 0.3 x3", (8, 1, 6, "gauss", 3, .3), ((3, 0), (2, 1))),
              ("8 phases, step 3/16, Gaussian 0.3 x3", (8, 3, 16, "gauss", 3, .3), ((2, 0), (2, 1)))]
    for name, (M, Kh, P, kind, L, bt), plans in shapes:
        c = E.cpm_candidate(M, Kh, P, kind, L, bt=bt, seed=21); Rs = 500 / max(c["wd"], c["wt"]); print(f"{name}: {Rs:.1f} symbols/s at 500 Hz (widths {c['wd'] * Rs:.0f} / {c['wt'] * Rs:.0f} Hz), exact search {P * M ** L} histories", flush=True)
        for Kp, new in plans:
            hist = P * M ** Kp
            if hist > 9000: continue
            t = time.time(); r, miss = reduced.rates(c, Kp, new, Rs, nsym if hist <= 1100 else nsym // 2, seed=9, snrs=SN, post=False)
            print(f"   {hist:5} histories, leaves out {L - Kp - new} old {new} new (misses {10 * np.log10(max(miss, 1e-12)):6.1f} dB): " + " ".join(f"{v:6.0f}" for v in r[:, 1]) + "   against today % " + " ".join(f"{100 * (v / w - 1):+5.1f}" for v, w in zip(r[:, 1], r0[:, 1])) + f"   ({time.time() - t:.0f} s)", flush=True)
            out.write(json.dumps(dict(name=name, Rs=Rs, hist=hist, Kp=Kp, new=new, miss=miss, rates=r.tolist(), today=r0.tolist())) + "\n"); out.flush()
