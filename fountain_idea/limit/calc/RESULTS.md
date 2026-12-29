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

| SNR in 3 kHz | Shannon | today, whole (bits) | best as a whole | bit/s | % of Shannon | % of peak-limited ref | gain over today | best constant-power | bit/s | gain |
|---|---|---|---|---|---|---|---|---|---|---|
| -18 dB | 66 | 62 (45) | 4 phases, step 3/8, Gaussian BT 0.3 x3 | 64 | 97% | 97% | +2% | 4 phases, step 3/8, Gaussian BT 0.3 x3 | 64 | +2% |
| -15 dB | 125 | 114 (83) | 4 phases, step 3/8, Gaussian BT 0.3 x3 | 118 | 94% | 94% | +4% | 4 phases, step 3/8, Gaussian BT 0.3 x3 | 118 | +4% |
| -12 dB | 232 | 194 (146) | 4 phases, step 3/8, Gaussian BT 0.3 x3 | 207 | 89% | 89% | +6% | 4 phases, step 3/8, Gaussian BT 0.3 x3 | 207 | +6% |
| -9 dB | 406 | 304 (242) | 8 phases, step 1/4, Gaussian BT 0.25 x4 | 329 | 81% | 82% | +8% | 8 phases, step 1/4, Gaussian BT 0.25 x4 | 329 | +8% |
| -6 dB | 663 | 425 (366) | 8 phases, step 3/16, Gaussian BT 0.3 x3 | 456 | 69% | 71% | +7% | 8 phases, step 3/16, Gaussian BT 0.3 x3 | 456 | +7% |
| -3 dB | 1001 | 537 (492) | 4 phases, step 1/4, half sine x2, then 3-symbol filter cut 0.4 | 589 | 59% | 65% | +10% | 8 phases, step 3/16, Gaussian BT 0.3 x3 | 565 | +5% |
| 0 dB | 1404 | 643 (608) | 8 phases, step 1/8, rectangular x1, then 3-symbol filter cut 0.3 | 743 | 53% | 61% | +16% | 8 phases, step 1/6, Gaussian BT 0.3 x3 | 660 | +3% |
| +3 dB | 1849 | 738 (716) | linear: 16 rings 4+12, roll-off 0.35 | 935 | 51% | 60% | +27% | 8 phases, step 1/8, raised cosine x4 | 775 | +5% |
| +6 dB | 2319 | 791 (787) | linear: 16 rings 4+12, roll-off 0.35 | 1201 | 52% | 62% | +52% | 8 phases, step 1/16, half sine x3 | 928 | +17% |
| +9 dB | 2802 | 800 (800) | linear: 32 rings 4+12+16, roll-off 0.35 | 1487 | 53% | 64% | +86% | 8 phases, step 1/16, half sine x3 | 1100 | +38% |
| +12 dB | 3293 | 800 (800) | linear: 32 rings 4+12+16, roll-off 0.1 | 1818 | 55% | 66% | +127% | 8 phases, step 1/16, half sine x3 | 1280 | +60% |

One bit at a time (a binary code, one pass):

| SNR in 3 kHz | today, one bit at a time | best one bit at a time | bit/s | % of Shannon | gain over today's bits | its whole |
|---|---|---|---|---|---|---|
| -18 dB | 45 | 2 phases, step 1/2, raised cosine x3 | 62 | 94% | +36% | 62 |
| -15 dB | 83 | 2 phases, step 1/2, raised cosine x3 | 112 | 89% | +35% | 113 |
| -12 dB | 146 | 2 phases, step 1/2, Gaussian BT 0.2 x4 | 191 | 82% | +30% | 194 |
| -9 dB | 242 | 2 phases, step 1/2, raised cosine x5 | 295 | 73% | +22% | 305 |
| -6 dB | 366 | 2 phases, step 1/2, raised cosine x6 | 405 | 61% | +11% | 418 |
| -3 dB | 492 | 4 phases, step 1/4, half sine x2, then 2-symbol filter cut 0.45 | 527 | 53% | +7% | 573 |
| 0 dB | 608 | linear: 8 phases, roll-off 0.35 | 703 | 50% | +16% | 710 |
| +3 dB | 716 | linear: 8 phases, roll-off 0.35 | 905 | 49% | +26% | 906 |
| +6 dB | 787 | linear: 16 phases, roll-off 0.35 | 1099 | 47% | +40% | 1105 |
| +9 dB | 800 | linear: 16 square, roll-off 0.35 | 1334 | 48% | +67% | 1334 |
| +12 dB | 800 | linear: 64 square, roll-off 0.1 | 1713 | 52% | +114% | 1734 |

"Peak-limited reference" is explained under References. Gains are against today's signal at 266.67 symbols/s.

## Every serious candidate: bit/s as a whole, with one bit at a time in brackets where it is more than 1.5% lower

Columns: SNR in 3 kHz, dB. Rings have no Gray labels here, so they show no bracket (not computed, not "no loss").

| shape | -18 | -15 | -12 | -9 | -6 | -3 | 0 | +3 | +6 | +9 | +12 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| *Shannon, 500 Hz, mean = peak* | *66* | *125* | *232* | *406* | *663* | *1001* | *1404* | *1849* | *2319* | *2802* | *3293* |
| *peak-limited reference* | *66* | *125* | *231* | *401* | *638* | *911* | *1216* | *1556* | *1930* | *2332* | *2758* |
| TODAY 8hs2: 8 phases, step 1/8, half sine x2, 266.67/s | 62 (45) | 114 (83) | 194 (146) | 304 (242) | 425 (366) | 537 (492) | 643 (608) | 738 (716) | 791 | 800 | 800 |
| 2 phases, step 1/2, half sine x2 | 62 | 112 | 188 | 281 | 360 | 395 | 399 | 400 | 400 | 400 | 400 |
| 2 phases, step 1/2, raised cosine x3 | 62 | 113 | 190 | 286 | 370 | 409 | 415 | 415 | 415 | 415 | 415 |
| 2 phases, step 1/2, Gaussian BT 0.2 x4 | 62 (61) | 114 (112) | 194 (191) | 296 | 389 | 438 | 449 | 450 | 450 | 450 | 450 |
| 2 phases, step 1/2, raised cosine x5 | 63 (59) | 115 (108) | 197 (187) | 305 (295) | 408 | 473 | 497 | 499 | 499 | 499 | 499 |
| 2 phases, step 1/2, raised cosine x6 | 63 (56) | 115 (103) | 199 (180) | 309 (290) | 418 (405) | 495 | 534 | 541 | 542 | 542 | 542 |
| 4 phases, step 1/4, half sine x2 | 62 (54) | 114 (99) | 195 (171) | 302 (275) | 414 (392) | 498 (487) | 539 | 546 | 547 | 547 | 547 |
| 4 phases, step 1/4, Gaussian BT 0.3 x3 | 63 (54) | 115 (97) | 198 (169) | 311 (274) | 433 (399) | 534 (512) | 599 | 620 | 621 | 621 | 621 |
| 4 phases, step 3/8, Gaussian BT 0.3 x3 | 64 (5) | 118 (18) | 207 (53) | 328 (143) | 440 (373) | 482 | 488 | 488 | 488 | 488 | 488 |
| 4 phases, step 1/4, Gaussian BT 0.3 x4 | 62 (53) | 114 (97) | 197 (169) | 310 (275) | 432 (399) | 533 (510) | 599 | 620 | 621 | 621 | 621 |
| 4 phases, step 1/4, raised cosine x6 | 62 (42) | 114 (76) | 197 (131) | 311 (213) | 436 (319) | 547 (419) | 649 (506) | 753 (596) | 849 (717) | 917 (874) | 939 |
| 8 phases, step 1/8, half sine x2 | 62 (45) | 114 (83) | 195 (147) | 305 (243) | 427 (367) | 540 (494) | 647 (611) | 743 (721) | 797 | 806 | 806 |
| 8 phases, step 1/6, Gaussian BT 0.3 x3 | 63 (5) | 117 (16) | 203 (47) | 323 (115) | 452 (220) | 564 (344) | 660 (501) | 728 (713) | 748 | 749 | 749 |
| 8 phases, step 1/16, half sine x3 | 60 (9) | 106 (24) | 177 (58) | 272 (120) | 380 (213) | 497 (329) | 625 (456) | 769 (593) | 928 (734) | 1100 (880) | 1280 (1034) |
| 8 phases, step 3/16, Gaussian BT 0.3 x3 | 63 (5) | 117 (17) | 204 (48) | 325 (117) | 456 (227) | 565 (476) | 646 (619) | 689 | 695 | 695 | 695 |
| 8 phases, step 1/4, Gaussian BT 0.25 x4 | 63 (6) | 117 (14) | 206 (42) | 329 (113) | 452 (239) | 543 (393) | 596 (552) | 610 | 611 | 611 | 611 |
| 8 phases, step 1/8, raised cosine x4 | 62 (39) | 114 (72) | 196 (126) | 308 (207) | 431 (310) | 547 (415) | 658 (506) | 775 (597) | 898 (701) | 1013 (861) | 1078 (1042) |
| 16 phases, step 1/16, half sine x2 | 62 (43) | 114 (79) | 195 (138) | 305 (227) | 427 (340) | 540 (458) | 650 (577) | 764 (703) | 881 (830) | 991 (958) | 1055 |
| 2 phases, step 1/2, half sine x2, then 2-symbol filter cut 0.35 | 55 | 101 | 174 | 271 | 367 | 420 | 431 | 432 | 432 | 432 | 432 |
| 4 phases, step 1/4, half sine x2, then 2-symbol filter cut 0.45 | 53 (47) | 99 (86) | 176 (150) | 290 (248) | 433 (379) | 573 (527) | 678 (654) | 728 | 736 | 736 | 736 |
| 4 phases, step 1/4, half sine x2, then 3-symbol filter cut 0.4 | 49 (44) | 92 (81) | 166 (141) | 278 (233) | 427 (359) | 589 (519) | 726 (678) | 806 (789) | 829 | 831 | 831 |
| 8 phases, step 1/8, rectangular x1, then 2-symbol filter cut 0.45 | 50 (39) | 93 (72) | 166 (129) | 277 (219) | 420 (346) | 575 (507) | 722 (676) | 854 (827) | 948 | 977 | 979 |
| 8 phases, step 1/8, half sine x2, then 2-symbol filter cut 0.25 | 50 (36) | 94 (68) | 168 (121) | 278 (200) | 422 (310) | 581 (459) | 732 (619) | 881 (775) | 1027 (942) | 1127 (1095) | 1155 |
| 8 phases, step 1/8, half sine x2, then 2-symbol filter cut 0.45 | 52 (38) | 98 (71) | 173 (125) | 284 (207) | 425 (322) | 574 (471) | 715 (621) | 855 (769) | 987 (925) | 1063 | 1078 |
| 8 phases, step 1/8, rectangular x1, then 3-symbol filter cut 0.3 | 41 (32) | 78 (61) | 142 (109) | 243 (182) | 384 (285) | 557 (426) | 743 (617) | 922 (824) | 1090 (1028) | 1201 | 1229 |
| 16 phases, step 1/16, rectangular x1, then 2-symbol filter cut 0.35 | 48 (35) | 90 (66) | 161 (119) | 269 (200) | 410 (314) | 570 (464) | 725 (632) | 872 (802) | 1022 (972) | 1172 (1136) | 1293 |
| linear: 16 phases, roll-off 0.35 | 27 (23) | 53 (44) | 101 (85) | 186 (159) | 320 (281) | 503 (456) | 709 (666) | 911 (886) | 1105 | 1291 | 1437 |
| linear: 16 rings 4+12, roll-off 0.35 | 22 | 43 | 83 | 154 | 272 | 447 | 673 | 935 | 1201 | 1407 | 1493 |
| linear: 16 square, roll-off 0.35 | 16 (13) | 32 (26) | 62 (51) | 117 (99) | 213 (185) | 362 (328) | 567 (538) | 814 | 1085 | 1334 | 1473 |
| linear: 32 rings 4+12+16, roll-off 0.1 | 12 | 23 | 45 | 86 | 162 | 291 | 489 | 758 | 1085 | 1449 | 1818 |
| linear: 32 rings 4+12+16, roll-off 0.35 | 18 | 36 | 70 | 131 | 235 | 397 | 616 | 884 | 1183 | 1487 | 1735 |
| linear: 4 phases offset, roll-off 0.75 | 39 | 75 | 138 | 238 | 371 | 499 | 571 | 585 | 586 | 586 | 586 |
| linear: 4 phases pi/4, roll-off 0.35 | 31 | 60 | 114 | 207 | 349 | 525 | 675 | 742 | 752 | 752 | 752 |
| linear: 64 square, roll-off 0.1 | 10 (8) | 20 (15) | 39 (31) | 77 (60) | 145 (116) | 262 (216) | 446 (379) | 699 (615) | 1008 (923) | 1358 (1298) | 1734 |
| linear: 8 phases, roll-off 0.35 | 27 (24) | 53 (46) | 102 (90) | 186 (168) | 321 (299) | 504 (486) | 710 | 906 | 1056 | 1120 | 1129 |

| shape | symbols/s | width by density / by total power, Hz | peak over mean, dB | histories per symbol | symbols run |
|---|---|---|---|---|---|
| TODAY 8hs2: 8 phases, step 1/8, half sine x2, 266.67/s | 266.7 | 496 / 380 | 0.00 | 512 | 100000 |
| 2 phases, step 1/2, half sine x2 | 399.5 | 500 / 443 | 0.00 | 8 | 100000 |
| 2 phases, step 1/2, raised cosine x3 | 415.1 | 500 / 421 | 0.00 | 16 | 100000 |
| 2 phases, step 1/2, Gaussian BT 0.2 x4 | 450.1 | 500 / 409 | 0.00 | 32 | 100000 |
| 2 phases, step 1/2, raised cosine x5 | 499.3 | 500 / 405 | 0.00 | 64 | 100000 |
| 2 phases, step 1/2, raised cosine x6 | 541.5 | 500 / 405 | 0.00 | 128 | 100000 |
| 4 phases, step 1/4, half sine x2 | 273.3 | 500 / 376 | 0.00 | 64 | 100000 |
| 4 phases, step 1/4, Gaussian BT 0.3 x3 | 310.5 | 500 / 388 | 0.00 | 256 | 100000 |
| 4 phases, step 3/8, Gaussian BT 0.3 x3 | 244.1 | 500 / 404 | 0.00 | 512 | 100000 |
| 4 phases, step 1/4, Gaussian BT 0.3 x4 | 310.5 | 500 / 388 | 0.00 | 1024 | 30000 |
| 4 phases, step 1/4, raised cosine x6 | 470.1 | 500 / 403 | 0.00 | 16384 | 8000 |
| 8 phases, step 1/8, half sine x2 | 268.7 | 500 / 382 | 0.00 | 512 | 100000 |
| 8 phases, step 1/6, Gaussian BT 0.3 x3 | 249.8 | 500 / 398 | 0.00 | 3072 | 30000 |
| 8 phases, step 1/16, half sine x3 | 532.9 | 500 / 391 | 0.00 | 8192 | 30000 |
| 8 phases, step 3/16, Gaussian BT 0.3 x3 | 231.7 | 500 / 401 | 0.00 | 8192 | 30000 |
| 8 phases, step 1/4, Gaussian BT 0.25 x4 | 203.6 | 500 / 413 | 0.00 | 16384 | 8000 |
| 8 phases, step 1/8, raised cosine x4 | 363.3 | 500 / 392 | 0.00 | 32768 | 8000 |
| 16 phases, step 1/16, half sine x2 | 266.4 | 500 / 383 | 0.00 | 4096 | 30000 |
| 2 phases, step 1/2, half sine x2, then 2-symbol filter cut 0.35 | 432.0 | 500 / 412 | 0.62 | 32 | 100000 |
| 4 phases, step 1/4, half sine x2, then 2-symbol filter cut 0.45 | 368.0 | 500 / 402 | 0.76 | 1024 | 30000 |
| 4 phases, step 1/4, half sine x2, then 3-symbol filter cut 0.4 | 415.4 | 500 / 409 | 1.13 | 4096 | 30000 |
| 8 phases, step 1/8, rectangular x1, then 2-symbol filter cut 0.45 | 326.3 | 500 / 403 | 1.07 | 4096 | 30000 |
| 8 phases, step 1/8, half sine x2, then 2-symbol filter cut 0.25 | 385.4 | 500 / 404 | 1.01 | 32768 | 8000 |
| 8 phases, step 1/8, half sine x2, then 2-symbol filter cut 0.45 | 359.3 | 500 / 399 | 0.80 | 32768 | 8000 |
| 8 phases, step 1/8, rectangular x1, then 3-symbol filter cut 0.3 | 410.1 | 500 / 410 | 1.93 | 32768 | 8000 |
| 16 phases, step 1/16, rectangular x1, then 2-symbol filter cut 0.35 | 336.6 | 500 / 400 | 1.24 | 65536 | 8000 |
| linear: 16 phases, roll-off 0.35 | 376.3 | 500 / 465 | 3.89 | none (no memory) | exact |
| linear: 16 rings 4+12, roll-off 0.35 | 376.3 | 500 / 465 | 4.86 | none (no memory) | exact |
| linear: 16 square, roll-off 0.35 | 376.0 | 500 / 465 | 6.19 | none (no memory) | exact |
| linear: 32 rings 4+12+16, roll-off 0.1 | 457.0 | 500 / 479 | 7.72 | none (no memory) | exact |
| linear: 32 rings 4+12+16, roll-off 0.35 | 376.2 | 500 / 465 | 5.66 | none (no memory) | exact |
| linear: 4 phases offset, roll-off 0.75 | 293.0 | 500 / 457 | 2.22 | none (no memory) | exact |
| linear: 4 phases pi/4, roll-off 0.35 | 376.2 | 500 / 465 | 3.31 | none (no memory) | exact |
| linear: 64 square, roll-off 0.1 | 456.6 | 500 / 479 | 8.27 | none (no memory) | exact |
| linear: 8 phases, roll-off 0.35 | 376.4 | 500 / 465 | 3.88 | none (no memory) | exact |

"Histories per symbol" is the size of the search that reads the signal exactly (today: 512). "Symbols run" is the
length of the fresh-seed run behind the row; standard errors are in `final.log` / `final2.log` (about 0.3% at 100000
symbols, 0.5% at 30000, 1% at 8000; at -18 dB up to 1.5%). The 2-phase half-sine row reads 500 Hz only because its skirt
lobe at +-320 Hz sits 0.1 dB under the line; at finer resolution it reads up to 692 Hz (`width_check2.py`).

## Worth building, ranked

**1. Two phases at 400 symbols/s for the weak-signal part of the stream.** Raised cosine over 3 symbols, 20 samples a
symbol: `KINDS["2rc3"] = (2, 20, 10, lambda t: np.where(abs(t) < 1.5, 1 + np.cos(2 * np.pi * t / 3), 0), 3)`. 469-481 Hz
by density, 403-406 Hz by total power, constant power, 16 histories instead of 512. No receiver change needed:
`limit/calc/two.py:two_rc` runs it on the shared bench (the known run has to be given as 0s and 1s).

| SNR in 3 kHz | -18 | -15 | -12 | -9 | -6 | -3 |
|---|---|---|---|---|---|---|
| as a whole, against today | 0% | -1% | -2% | -6% | -13% | -24% |
| one bit at a time, against today's | +36% | +35% | +29% | +18% | +1% | -17% |
| measured, white noise, 16 trials (airtime: 2 phases / 8 phases, s) |  | +13% (13.94 / 15.76) | +12% (7.59 / 8.46) | +3% (4.93 / 5.06) | -8% (3.67 / 3.40) |  |
| measured, quiet fading (0.5 ms, 0.1 Hz), 24 trials |  |  | +8% (11.75 / 12.70) |  |  |  |
| measured, moderate fading (1 ms, 0.5 Hz), 24 trials |  |  | +14% (9.89 / 11.23) |  | -6% (4.85 / 4.58) |  |
| measured, disturbed fading (2 ms, 1 Hz), 24 trials |  |  | +20% (10.05 / 12.01) |  |  |  |
| measured, the project's measured paths, 24 trials |  |  | +16% (9.62 / 11.11) |  | -4% (4.58 / 4.39) |  |

Measured = `limit/bench.py`, seed0 2000, the same trials for both, paired standard error 1-3 points; the 8-phase
reference is `8hs2-patient` (give-up rule off, as for the 2 phases) except white noise at -9 and -6 dB, where only
`8hs2` was on file. Delivered at -15 dB: 73 bit/s, 59% of Shannon, against 64 (51%).
So: 8 phases first, 2 phases for whoever is still listening (idea 1 of CONTEXT, with 2 rather than 4 as the thin end);
crossover with today's receiver near -8 dB. Against today's receiver as shipped (give-up rule on) the gain at -12 dB
is larger: +13% white, +25% quiet, +19% moderate, +39% disturbed, +18% measured paths.
Variants measured (white noise, 16 trials): raised cosine over 5 symbols at 500 symbols/s (16 samples, 64 histories)
holds on further up, +1 / +8 / +11 / +3% at -15 / -12 / -9 / -6 dB (15.53 / 7.85 / 4.55 / 3.31 s), but it is 500-508 Hz wide,
over the line at fine resolution; at 18 samples (444 symbols/s, 445-452 Hz) the advantage is gone (+3 / +3 / -5% at
-12 / -9 / -6 dB). Today's half-sine pulse at 20 samples reads the same as the 3-symbol one on paper and measured 2-4
points better (13.44 / 7.40 / 4.86 s) but its skirt lobe sits ON the 26 dB line (500 Hz at coarse resolution, up to
692 Hz at fine): not safe to rely on. So inside the width rule the 2-phase gain is confined to below about -8 dB.

**2. Today's 8 phases, faster, through a short filter, for the strong-signal start of the stream.** 22 samples a
symbol (364/s), then a 2-symbol Hamming low-pass (cut-off 0.45 symbol rates): ripple 0.80 dB, widths 500 / 399 Hz. As a
whole against today: -16 / -14 / -11 / -7 / 0 / **+7 / +11 / +16 / +25 / +33%** at -18 .. +9 dB. One bit at a time it only wins
from 0 dB (+2 / +7 / +18% at 0 / +3 / +6). The exact search grows to 32768 histories; whether a smaller search keeps the
gain is not settled. The 4-phase version (368/s, ripple 0.76 dB, 1024 histories) is the cheap half: +2 / +7 / +6% as a
whole at -6 / -3 / 0 dB, and one bit at a time +2 to +8% at every strength up to +3 dB.

**3. Sixteen phases at today's rate and pulse, only if listeners above +3 dB matter.** Same width, 4096 histories: as a
whole +1 / +3 / +11 / +24 / +32% at 0 / +3 / +6 / +9 / +12 dB, nothing below. One bit at a time it is 5-7% WORSE than today
below +3 dB, so it needs a reading better than one-pass binary.

**4. Linear rings, only for +3 dB and up and only with a new receiver.** 16 points (4 + 12) at +3 to +6 dB, 32 points
(4 + 12 + 16) above; root-raised-cosine roll-off 0.35, 376 symbols/s; peak over mean 4.9-5.7 dB. +27 / +52 / +86 / +127%
at +3 / +6 / +9 / +12 dB (the last at roll-off 0.1). Loses 6-65% below 0 dB. A different modem, not a variant of this one.

**5. Larger phase step, only for a receiver that reads the signal as a whole.** 4 phases, step 3/8 instead of 1/4,
Gaussian x3, 244 symbols/s, the same 512 histories as today: as a whole +2 / +4 / +6 / +8 / +3% at -18 .. -6 dB (94% of
Shannon at -15 dB, 81% at -9). One bit at a time it gives almost nothing (5 / 18 / 53 bit/s at -18 / -15 / -12 dB) because
no symbol lands on a fixed set of phases. Worth it only together with idea 2 of CONTEXT (a code that works with the
search).

Marginal: **4 phases in the middle** (Gaussian BT 0.3 over 3 symbols, 310 symbols/s, 256 histories). One bit at a time
+18 / +17 / +15 / +13 / +9 / +4% against today's at -18 .. -3 dB, but 2 phases beat it below about -6 dB, so it leads only
between -6 and -2 dB and by under 10%. CONTEXT's earlier real test of 4 phases gave +7% at -15 dB (6 trials).

## Not worth it

- **Longer, smoother pulses at the usual step** (8 phases raised cosine x4 at 363/s; 4 phases x6 at 470/s): as a whole
  the same as today below 0 dB (+1-2%, inside the noise), +5% at +3, +14% at +6; one bit at a time 14-16% WORSE than
  today from -18 to -3 dB; 32 to 64 times the search.
- **One-symbol pulses** of any kind: the skirts force 110-250 symbols/s; 3-20% under today from -12 dB up.
- **Linear shapes below 0 dB**: the peak-to-mean ratio is lost power. Best is offset 4-phase, roll-off 0.75 (2.2 dB):
  75 against 114 bit/s at -15 dB, 371 against 425 at -6.
- **Half the usual step at 450-530 symbols/s** (8 or 16 phases): the best constant-power shapes above +6 dB (1280
  bit/s at +12) but 23-30% under linear rings there, and 4-11% under today up to -3 dB; hopeless one bit at a time.
- **A 1-symbol filter**: 0.3 dB ripple, 302 symbols/s, +2-5% from -6 to 0 dB (screening figures). **A 3-symbol
  filter**: +10% at -3 dB for 4 phases but 1.1-1.9 dB of ripple and -19 to -31% at -15 dB.
- **Filtering the 2-phase signal**: loses 0.6 dB of power for 8% more symbols; worse than unfiltered below -6 dB.
- **4 phases at today's rate, as a whole**: equal to 8 phases up to -9 dB, then behind (-3% at -6, -7% at -3).

## References

- **Shannon, CONTEXT's figure**: 500 log2(1 + 6 snr), mean power = peak. An upper bound for a signal strictly inside
  500 Hz; the 26 dB rule lets 0.25% of the power fall outside, which is not enough to matter.
- **Peak-limited reference** (`peakcap.py`): the capacity of a channel whose input is limited in peak, not mean, one
  complex sample at a time (Shamai and Bar-David 1995, after Smith 1971), at 500 samples/s, computed here by
  Blahut-Arimoto over ring radii. It bounds any signal strictly inside 500 Hz whose envelope stays under the peak,
  because its Nyquist samples obey the same limit. It equals Shannon to 1% up to -9 dB, is 96% of it at -6 dB, 91% at
  -3 dB, 87% at 0 dB and 83-84% from +3 dB up. Up to -3 dB the best input is ONE ring: constant power is the right kind
  of signal for weak signals, and rings inside it appear only from 0 dB. So "percent of Shannon" overstates the
  reachable gap by about a sixth above 0 dB and hardly at all below -6 dB.
- **What I do not have**: the true capacity of a continuous-time signal under a peak-envelope limit AND the 26 dB width
  rule. The sample-wise bound ignores that a band-limited signal overshoots between its samples; the true figure is
  lower, by an amount I cannot give. Only the two references above.

## Method and checks

- One engine (`engine.py`): a forward-backward sum over every history of any signal of the form "known rotation x
  phase state x waveform of the last K symbols", 16 samples a symbol, symbol rate free. A filter's memory is carried
  exactly (K grows by the filter's length). Linear shapes with a root-raised-cosine filter have no memory, so their
  rates are the standard constellation ones at mean power = peak / (peak over mean), by Gauss-Hermite integration.
- Reproduces today's signal (`check.py`, and the first row above): 113.5 / 194.5 / 304.2 / 425.1 / 537.3 bit/s at -15 ..
  -3 dB against CONTEXT's 114 / 196 / 306 / 427 / 539; one bit at a time 0.312 / 0.549 / 0.907 / 1.371 / 1.845 bits a symbol
  against 0.313 / 0.552 / 0.916 / 1.383 / 1.856; widths 496 / 380-383 Hz against 497 / 382. Mine run about 1% low
  throughout, inside the scatter of the earlier 40000-symbol runs.
- Every rate saturates at log2(phases) x symbol rate at high SNR (3.000 and 2.000 bits a symbol at +30 dB).
- Screening: 348 constant-power shapes and 88 filtered ones at 2500-6000 symbols (data seed 0). Reported figures:
  fresh data and noise (seed 11), longer runs. The best of 346 noisy figures flattered the winners by 3-5% at weak
  signal; the fresh runs removed that (one shape fell from 65 / 120 / 207 to 62 / 114 / 197).
- Width: `widths` in `engine.py` is `limit/scratch/widths4.py`'s rule (the same as `explore/compare.py:shape`, about the
  centroid, 2-3 Hz resolution). For every constant-power and filtered shape the density reading is the wider one.
  `width_check.py` repeats it on the project's own generator at 8 kHz for the shapes proposed.
- Linear shapes: peak is the highest sample of 200000 symbols; the level passed 1 time in 10000 is 0.2-1.2 dB lower.

## Not settled

- Whether the receiver can read today's 8 phases as a whole at weak signal. If it can, 2 phases buy nothing below -12
  dB (the two carry the same as a whole); the measured +13% says today's receiver cannot. The two routes compete for
  the same loss.
- The 2-phase measurements: 16 trials in white noise at four strengths, 24 on each fading channel at -12 dB (two of
  them also at -6 dB); nothing at -15 dB on fading. Known symbols were left at 5 in 40 (shorter in time at 400
  symbols/s). How to splice two alphabets into one stream, and where to switch, was not tried.
- The best 2-phase pulse between -9 and -6 dB: on paper 5- and 6-symbol pulses at 500-540 symbols/s lead there, but
  the one measured only won while sitting on the width line.
- The filtered shapes with a search smaller than exact; and any filter other than a Hamming-windowed low-pass.
- One-bit-at-a-time figures use Gray labels on the tone or on the phase reached. Other labels were not tried.
- The true worst-case peak of the linear shapes, and what clipping the rare peaks would return.
- Differences under 1% between constant-power shapes below -9 dB are inside the noise of these runs.

## Files (all in `limit/calc/`)

`engine.py` engine; `check.py` reproduction of CONTEXT; `sweep.py`, `sweep2.py`, `sweep3.py` -> `cpm_sweep.jsonl`
(constant power); `filt.py`, `filt2.py`, `filt3.py` -> `filt.jsonl` (filtered); `linear.py` -> `linear.json`;
`peakcap.py` -> `peakcap.json`; `final.py` -> `final.jsonl` (fresh seeds); `tables.py` -> the tables above; `report.py`
ranks the screening files; `width_check.py`, `width_check2.py`, `width_check3.py`; `two.py` bench factories,
`bench_two.jsonl` and `bench_two*.log` their runs; `parts/` the text this file is assembled from.
Run any of them as `cd limit/calc && uv run --with numba --with numpy --with scipy python NAME.py`.

## TL;DR

- Below -9 dB all constant-power shapes carry the same; switch the weak-signal part of the stream to 2 phases at 400
  symbols/s (raised cosine x3): +35% on paper for a one-pass binary read at -15 dB, +13% measured with today's
  receiver untouched, +8 to +20% on the four fading channels at -12 dB; it loses above about -8 dB.
- From -6 to 0 dB today's shape is within 7-16% of the best found; a short filter at a faster symbol rate gives
  +7-11% at -3 to 0 dB as a whole; nothing found gets past 69 / 59 / 53% of Shannon at -6 / -3 / 0 dB.
- From +3 dB linear rings win by 27% to 2.3x, but that is another modem; within this one, 16 phases add 3-32% there.
- The peak limit itself costs under 10% up to -3 dB and about a sixth above 0 dB (Shamai-Bar-David reference).
- Not settled: whether an as-a-whole reading of 8 phases would make 2 phases unnecessary; filtered shapes with a
  practical search; 2 phases on the quiet and disturbed channels.
