import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from scipy.signal import ShortTimeFFT
from scipy.signal.windows import gaussian

w = pd.read_parquet('modulation_time_frequency.parquet')
s = pd.read_parquet('modulation_time_frequency_symbols.parquet')
FS, T = 8000, 0.00375
KNOWN, DATA, INK = '#E69F00', '#0072B2', '#333333'
x = (w.re + 1j * w.im).to_numpy()
A, B = 98, 115                                   # symbols shown close up
runs = s[s.known].groupby((~s.known).cumsum()[s.known]).k.agg(['min', 'max'])   # stretches of known symbols
mid = lambda k: (k + 1.0) * T                    # middle of symbol k's glide
hold = lambda k: (k + 1.5) * T                   # moment its phase is named

fig, ax = plt.subplots(3, 1, figsize=(13, 13.5), constrained_layout=True, height_ratios=[1.05, 1, 1.05])
fig.suptitle('Our signal: one steady-power tone whose pitch glides to steer its phase', fontsize=17, fontweight='bold')

# 1: as a waterfall
a = ax[0]
st = ShortTimeFFT(gaussian(160, 26), hop=8, fs=FS, fft_mode='centered', mfft=2048)
P = 10 * np.log10(st.spectrogram(x) + 1e-20)
P -= P.max()
a.imshow(P, origin='lower', aspect='auto', extent=np.array(st.extent(len(x))) * [1000, 1000, 1, 1], cmap='magma', vmin=-32, vmax=0)
a.set(xlim=(0, 1200), ylim=(-300, 300))
for r in runs.itertuples():
    c, d = r.min * T * 1000, (r.max + 2) * T * 1000
    if c < 1200:
        a.plot([c, d], [235, 235], color=KNOWN, lw=6, solid_capstyle='butt')
a.text(6, 254, 'known opening (20 symbols)', color=KNOWN, fontsize=12)
a.text(400, 254, 'known runs of 5 symbols, about every 40', color=KNOWN, fontsize=12)
a.axvspan(A * T * 1000, B * T * 1000, fill=False, ec='white', lw=1.6, ls='--')
a.text(B * T * 1000 + 6, -280, 'close-up below', color='white', fontsize=12)
a.set_title('1. On a waterfall, 1.2 seconds: a ribbon, its bright part about 250 Hz wide (colours span 32 dB)', loc='left', fontsize=14)
a.set_ylabel('Hz from centre', fontsize=12)
a.set_xlabel('Time (ms)', fontsize=12)

# 2: pitch close up
a = ax[1]
q = w[(w.t >= A * T) & (w.t <= B * T)]
for i in range(-7, 8, 2):
    a.axhline(i * 100 / 6, color='#bbbbbb', lw=0.8, zorder=0)
a.plot(q.t * 1000, q.hz, color=INK, lw=2.4)
a.set_yticks([i * 100 / 6 for i in range(-7, 8, 2)], [f'{i * 100 / 6:+.0f}' for i in range(-7, 8, 2)])
a.set(ylim=(-140, 140))
a.set_title('2. Close up, 64 ms: the pitch never jumps, it glides among 8 tones 33 Hz apart', loc='left', fontsize=14)
a.set_ylabel('Hz from centre', fontsize=12)

# 3: phase
a = ax[2]
z = s[(s.k >= A) & (s.k <= B - 2)]
for i in range(8):
    a.axhline(i * 45, color='#dddddd', lw=0.8, zorder=0)
for r in z.itertuples():
    c = KNOWN if r.known else DATA
    off = (r.actual - r.named + 180) % 360 - 180
    a.plot([hold(r.k) * 1000] * 2, [r.named, r.named + off], color=c, lw=2, alpha=0.6)
    a.plot(hold(r.k) * 1000, r.named + off, 'o', ms=7, mfc='white', mec=c, mew=1.6)
    a.plot(hold(r.k) * 1000, r.named, 's', ms=13, color=c)
    a.text(hold(r.k) * 1000, -72, 'known' if r.known else r.bits, ha='center', va='center', fontsize=10.5 if r.known else 13, color=c, family='sans-serif' if r.known else 'monospace')
a.set_yticks(range(0, 360, 45), [f'{i}°' for i in range(0, 360, 45)])
a.set(ylim=(-95, 375))
a.text(A * T * 1000 + 0.4, -72, 'bits:', fontsize=12, va='center', color=INK)
a.plot([], [], 's', ms=11, color=DATA, label='phase named by 3 message bits')
a.plot([], [], 's', ms=11, color=KNOWN, label='known in advance: phase reference')
a.plot([], [], 'o', ms=7, mfc='white', mec=INK, mew=1.6, label='actual phase, pulled by neighbours')
a.legend(loc='lower center', bbox_to_anchor=(0.5, -0.3), ncol=3, fontsize=11.5, frameon=False)
a.set_title('3. Same 64 ms: the message is in the phase, 8 choices 45° apart, one every 3.75 ms', loc='left', fontsize=14)
a.set_ylabel('Phase, steady drift removed', fontsize=12)
a.set_xlabel('Time (ms)', fontsize=12)

for a in ax[1:]:
    a.set_xlim(A * T * 1000, B * T * 1000)
    a.spines[['top', 'right']].set_visible(False)
    for r in runs.itertuples():
        lo, hi = mid(r.min) - T / 4, hold(r.max) + T / 2
        if hi > A * T and lo < B * T:
            a.axvspan(lo * 1000, hi * 1000, color=KNOWN, alpha=0.13, lw=0)
            if a is ax[1]:
                a.text((lo + hi) * 500, 127, 'known run', color='#9a6a00', ha='center', fontsize=12)
for a in ax:
    a.tick_params(labelsize=11)

fig.text(0.99, 0.002, 'modulation_time_frequency', fontsize=7, color='gray', alpha=0.3, ha='right', va='bottom')
plt.savefig('modulation_time_frequency.png', dpi=150, bbox_inches='tight')
plt.show()
