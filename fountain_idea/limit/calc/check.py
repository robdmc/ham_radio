"""Check the engine against the figures in CONTEXT.md (8 phases, half sine over two symbols, 266.67 symbols/s) and against limit/scratch/bicm.py."""
import sys, time
import numpy as np
sys.path.insert(0, "../scratch")
import engine as E
want = {8: {-15: (.429, .370, .313), -12: (.735, .636, .552), -9: (1.149, 1.014, .916), -6: (1.602, 1.459, 1.383), -3: (2.022, 1.889, 1.856), 0: (2.416, 2.294, 2.288)},
        4: {-15: (.426, .383, .373), -12: (.728, .661, .644), -9: (1.126, 1.047, 1.028), -6: (1.532, 1.464, 1.456), -3: (1.833, 1.798, 1.797)}}
for M in (8, 4):
    t = time.time(); c = E.cpm_candidate(M, 1, M, "hs", 2); Rs = 8000 / 30
    print(f"{M} phases: width at 266.67 symbols/s: density {c['wd'] * Rs:.0f} Hz, total power {c['wt'] * Rs:.0f} Hz, 99% {c['w99'] * Rs:.0f} Hz   (CONTEXT: {'497/382/309' if M == 8 else '485/368/300'})")
    r = np.mean([E.cpm_rates(c, Rs, 20000, (-15, -12, -9, -6, -3, 0, 12, 30), seed=sd)[1] for sd in (0, 1)], 0)
    for row in r[:, :6]:
        w = want[M].get(int(row[0])); print(f"  {row[0]:5.0f} dB  whole {row[1]:.3f}  symbol(tone) {row[2]:.3f}  bits(tone) {row[3]:.3f}  symbol(phase) {row[4]:.3f}  bits(phase) {row[5]:.3f}" + (f"   CONTEXT whole/symbol/bits {w}" if w else ""))
    print(f"  {time.time() - t:.1f} s", flush=True)
