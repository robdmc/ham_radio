import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

d = pd.read_parquet('glide_overlap.parquet')
t = d.t.values
COL = {'A': '#0072B2', 'B': '#D55E00', 'C': '#009E73'}
GLIDES = {  # start, move, bits, end point
    'A': (0, 112.5, '101', 112.5),
    'B': (1, -67.5, '000', 45.0),
    'C': (2, 157.5, '100', 202.5),
}
deg = lambda x: f'{x:+g}°'.replace('-', '−')

fig, (a1, a2, a3) = plt.subplots(3, 1, figsize=(13, 12.5), sharex=True, constrained_layout=True,
                                 gridspec_kw={'height_ratios': [3.3, 4, 1.7]})

# 1. each glide alone, in its own lane
base = {'A': 330, 'B': 262, 'C': 0}
for k, (s, move, bits, end) in GLIDES.items():
    y = base[k] + d[k].values
    on = (t >= s) & (t <= s + 2)
    a1.plot(t, y, color=COL[k], lw=1.5, alpha=.35)
    a1.fill_between(t[on], base[k], y[on], color=COL[k], alpha=.15, lw=0)
    a1.plot(t[on], y[on], color=COL[k], lw=4, solid_capstyle='round')
    a1.plot(s + 1, base[k] + move / 2, 'o', ms=10, mfc='white', mec=COL[k], mew=2.5, zorder=5)
    a1.annotate(f'halfway: {deg(move / 2)}', (s + 1, base[k] + move / 2), xytext=(12, -4 if move > 0 else 6),
                textcoords='offset points', fontsize=11.5, color=COL[k], va='center')
    a1.text(s + 2.05, base[k] + move + (12 if s < 2 else 0), f'done: {deg(move)}', fontsize=12, color=COL[k],
            fontweight='bold', va='bottom' if s < 2 and move > 0 else 'center')
    mid = base[k] + move / 2
    a1.text(-1.28, mid, k, fontsize=30, fontweight='bold', color=COL[k], va='center')
    a1.text(-1.02, mid, f'bits {bits} pick {end:g}°\nfrom {end - move:g}°, that is\na move of {deg(move)}', fontsize=12, color=COL[k], va='center')
a1.set_ylim(-25, 490)
a1.set_title('1.  Each symbol on its own: three bits pick an end point, and one smooth glide goes there', loc='left', fontsize=15, fontweight='bold')

# 2. the sum
for i in range(4):
    for a in (a1, a2, a3):
        a.axvspan(i, i + 1, color='#eef1f5' if i % 2 else 'white', zorder=0, lw=0)
a2.plot(t, d.total, color='black', lw=4.5, zorder=4)
for k, (s, move, bits, end) in GLIDES.items():
    now = float(np.interp(s + 2, t, d.total))
    a2.plot(s + 2, end, 'o', ms=15, mfc='white', mec=COL[k], mew=3, zorder=6)
    if abs(now - end) > 1:
        a2.annotate('', (s + 2, now), xytext=(s + 2, end), zorder=5,
                    arrowprops=dict(arrowstyle='-|>', color=COL['ABC'['ABC'.index(k) + 1]], lw=2.5, shrinkA=9, shrinkB=3))
a2.text(1.93, 124, "A's end point, 112.5°", fontsize=12, color=COL['A'], ha='right', va='center', fontweight='bold')
a2.text(2.07, 143, 'missed by 33.75°:\nB is already half done', fontsize=11.5, color=COL['B'], va='center')
a2.text(2.93, 38, "B's end point, 45°", fontsize=12, color=COL['B'], ha='right', va='center', fontweight='bold')
a2.text(3.07, 72, 'missed by 78.75°:\nC is already half done', fontsize=11.5, color=COL['C'], va='center')
a2.text(4.07, 202.5, "C's end point,\n202.5°. Hit only\nbecause no glide\nfollows it here", fontsize=11.5, color=COL['C'], va='center')
slots = [[('A 1st half', 56.25, 'A')], [('A 2nd half', 56.25, 'A'), ('B 1st half', -33.75, 'B')],
         [('B 2nd half', -33.75, 'B'), ('C 1st half', 78.75, 'C')], [('C 2nd half', 78.75, 'C')]]
for i, parts in enumerate(slots):
    for j, (name, v, k) in enumerate(parts):
        a2.text(i + .5, 312 - 19 * j, f'{name}  {deg(v)}', color=COL[k], fontsize=12.5, ha='center', va='center')
    a2.text(i + .5, 270, f'total {deg(sum(p[1] for p in parts))}', fontsize=12.5, ha='center', va='center', fontweight='bold')
a2.axhline(252, color='#999999', lw=.8)
a2.set_ylim(-12, 328)
a2.set_yticks([0, 45, 90, 135, 180, 225])
a2.set_yticklabels([f'{y}°' for y in (0, 45, 90, 135, 180, 225)], fontsize=12)
a2.tick_params(axis='y', length=0, pad=-150)
a2.text(-1.28, 112, "the signal's\nactual phase", fontsize=13, fontweight='bold', va='center')
a2.set_title('2.  Overlap: the phase at any moment is all the glides added together', loc='left', fontsize=15, fontweight='bold')

# 3. what goes out
a3.plot(t, d.plain, color='#9aa3ad', lw=1.8, ls=(0, (4, 2)))
a3.plot(t, d.sent, color='black', lw=2.8)
a3.text(-1.28, .75, 'transmitted', fontsize=13, fontweight='bold', va='center')
a3.text(-1.28, -.45, 'plain carrier,\nfor comparison\n(both slowed down\nto show the cycles)', fontsize=12, color='#6b7580', va='center')
a3.text(4.07, 0, 'same height\nthroughout:\nonly the timing\nof the peaks\nshifts', fontsize=11.5, va='center')
a3.set_ylim(-1.35, 1.35)
a3.set_yticks([])
a3.set_title('3.  What is transmitted: a carrier pushed ahead by exactly the phase in panel 2', loc='left', fontsize=15, fontweight='bold')

a1.set_yticks([])
for a in (a1, a2, a3):
    a.set_xlim(-1.32, 4.75)
    for i in range(5):
        a.axvline(i, color='#7a828c', lw=1, ls=':', zorder=1)
    for s in a.spines.values():
        s.set_visible(False)
a3.set_xticks(range(5))
a3.set_xticklabels([str(i) for i in range(5)], fontsize=13)
a3.set_xlabel('time, in symbols (one symbol = 3.75 ms)', fontsize=13)

fig.text(0.99, 0.002, 'glide_overlap', fontsize=7, color='gray', alpha=0.3, ha='right', va='bottom')
plt.savefig('glide_overlap.png', dpi=150, bbox_inches='tight')
plt.show()
