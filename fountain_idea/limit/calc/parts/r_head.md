# What any signal can carry under the two limits, and which shape to use where

Track `calc`, 2026-12-28, 22:05-22:50 EST. White noise, known steady channel. The two limits: peak envelope power 1; no
wider than 500 Hz by the 26 dB rule. SNR is in 3 kHz against PEAK power. Every figure is bit/s the signal carries
(information rate x symbol rate): no known symbols, no code loss, no checksum. "As a whole" is the limit for any
receiver; "one bit at a time" is what a binary code collects in one pass, the rest unknown (Gray labels, on the tone or
on the phase reached, whichever reads better). Each shape's symbol rate is set so the wider of its two 26 dB readings is
exactly 500 Hz.

## The answer

1. **-18 to -9 dB: the shape barely matters, the reading does.** As a whole, the sensible constant-power shapes
   sit within 4% of today's at -15 dB and within 8% at -9 dB (today's is 95 / 91 / 84% of Shannon at -18 / -15 / -12 dB,
   the best found 97 / 94 / 89%). But
   today's 8 phases hand a one-pass binary decoder only 73-80% of what they carry; **2 phases at 400 symbols/s hand
   it all**: 112 against 83 bit/s at -15 dB (+35%), 189 against 146 at -12 (+29%), 286 against 242 at -9 (+18%).
   With the receiver as built, unchanged, same seeds: **+13% at -15 dB, +12% at -12, +3% at -9, -8% at -6** in white
   noise (16 trials); at -12 dB on fading **+8% quiet, +14% moderate, +20% disturbed, +16% measured paths** (24
   trials each); at -6 dB on fading -6% and -4%.
2. **-6 to 0 dB: today's shape is within 7-16% of the best found, and nothing closes the gap to Shannon.** The best as
   a whole are a larger phase step with a 3-symbol Gaussian pulse (+7% at -6 dB) and today's shape run faster through
   a 2-symbol low-pass filter with 0.8-1.0 dB of ripple (+7-8% at -3 dB, +11-14% at 0 dB). Best found: 69 / 59 / 53% of
   Shannon at -6 / -3 / 0 dB. The loss here is the price of a peak limit plus the 26 dB skirt rule, not of the alphabet.
3. **+3 dB and up: linear shapes with rings win** though they pay 4-8 dB of peak over mean: +27% at +3 dB, +52% at
   +6, +86% at +9, 2.3x at +12. The best constant-power shape there is +5 / +17 / +38 / +60%.

## Best shape at each strength

As a whole (limit for any receiver):

