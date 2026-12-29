"""Round 6: claims against truth, pass by pass, for the 64-valued code's loop (nbh.Nbh, settings as nonbin.modem:nb unless given), tries that read and tries that do not.
usage: nbtable.py CHANNEL SNR AIRTIME[,AIRTIME..] TRIALS SEED0 [key=value ...]   (keys: inmul, back=weak,plain, sched)"""
import sys, numpy as np
sys.path.insert(0, "/Users/rob/rob/repos/ham_radio/fountain_idea/limit"); sys.path.insert(0, "/Users/rob/rob/repos/ham_radio/fountain_idea/explore")
import bench, nbh, look
channel, snr, airs, trials, seed0 = sys.argv[1], float(sys.argv[2]), [float(a) for a in sys.argv[3].split(",")], int(sys.argv[4]), int(sys.argv[5]); k = {}
for a in sys.argv[6:]: key, v = a.split("="); k[key] = tuple(float(x) for x in v.split(",")) if "," in v else float(v)
m = nbh.make(**k)(128); R = {True: {}, False: {}}; count = {True: 0, False: 0}
for seed in range(seed0, seed0 + trials):
    body, y = look.signal(m, channel, snr, seed); m.truth = m.units_of(body); yy = m.front(y)
    for air in airs:
        n = m.count(air); end = int((.25 + m.when(n) / 8000 + .014) * 8000) - 120; ok = m.attempt(yy[:end], n) == body; count[ok] += 1
        for row in m.rows: R[ok].setdefault(row[0], []).append(row[1:])
print(f"{channel} {snr:g} dB, {airs} s heard, {trials} signals from seed {seed0}, settings {k or 'as built'}: {count[True]} tries read, {count[False]} not")
for ok in (True, False):
    if not R[ok]: continue
    print(f"  tries that {'READ' if ok else 'do NOT read'}; per pass: tries still running, scale chosen | INTO the code: claims, holds, best power on the raw likelihoods (holds then) | BACK to the search: claims, holds, best power on the code's word (holds then), power used")
    for ps in sorted(R[ok]):
        if ps in (1, 2, 3, 4, 6, 8, 12, 16, 24, 32, 40):
            a = np.mean(R[ok][ps], 0); print(f"    pass {ps:2d}: {len(R[ok][ps]):3d}  x{a[0]:.2f} | {a[1]:.3f} {a[2]:.3f}  x{a[3]:.2f} ({a[4]:.3f}) | {a[5]:.3f} {a[6]:.3f}  x{a[7]:.2f} ({a[8]:.3f})  x{a[10]:.2f}", flush=True)
