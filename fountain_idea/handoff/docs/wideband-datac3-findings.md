# Blind wideband DATAC3 reception: simulation findings (Dec 2026)

Question: can one SDR find and decode every DATAC3 packet in a band with no channel assignments?
Answer in simulation: yes.

## Method
- Real DATAC3 packets from libcodec2 1.2 (3.41 s with preamble and postamble), complex band at 128 kHz, 100 kHz searched.
- Detector: normalized correlation against preamble and postamble at every frequency (6.8 Hz grid) and time (1 ms). Threshold 0.28.
- Each hit is retuned to 1500 Hz and passed to the stock receiver (freedv_rawdatarx; freedv_rawdatacomprx decoded nothing for this mode).
- Channel: two-path Watterson, 2 ms delay, 1 Hz spread (Codec2's "MPP").
- SNR is in 3 kHz against average noise power.
- Static: synthetic broadband crashes. "typical" Vd 5.5 dB in 200 Hz, "stormy" 6.5 dB. This is an assumed model, not a 40 m recording.

## Isolated packets, 120 per cell, decoded blind
| SNR | Hiss | Typical static | Stormy static |
|---|---|---|---|
| -3 dB | 13 | 110 | 95 |
| 0 dB | 85 | 114 | 101 |
| 3 dB | 117 | 105 | 107 |
| 6 dB | 119 | 114 | 112 |
| 10 dB | 119 | 119 | 112 |

- Detector found 1,791 of 1,800. Blind decodes 1,542 vs 1,546 when told exact frequency and time.
- Known-position decode at 0 dB in hiss: 89/120 (74%), matching Codec2's published 74/100.
- Static results use a whole-band blanker (median power across the band each 1 ms). Without it, known-position decodes at -3 dB in typical static fell from 111 to 36.

## Crowding: 40 kHz, 3 to 28 dB signals, fading, typical static
| Signals on air | Random | Grid + slots | Grid + slots, no shared channels |
|---|---|---|---|
| 5 | 56/65 (86%) | 53/60 (88%) | 55/60 (92%) |
| 10 | 107/130 (82%) | 93/120 (78%) | 101/120 (84%) |
| 20 | 152/261 (58%) | 160/240 (67%) | 188/240 (78%) |

One run per cell, so differences of several points are noise.

## S7/S8 noise with CW and SSB (added after the first run)
Simulated, not recorded: real 40 m IQ on Zenodo (records 848699 and 848305) could not be downloaded from the workspace.
- Steady noise floor set to S7 (-85 dBm) or S8 (-79 dBm) in 3 kHz, with "typical" crashes on top (average about 10 dB above the floor).
- Interference: 20 keyed CW stations (S6 to S9+20) and 5 LSB voice signals (S7 to S9+20 peak) in 100 kHz. About 8% of the band was more than 6 dB above quiet.
- Ten DATAC3 signals at a time, 80 packets per cell, poor-path fading. Percent decoded blind.

| Noise | Placement | S6 | S7 | S8 | S9 | S9+10 |
|---|---|---|---|---|---|---|
| S7 | no interference | 0 | 48 | 92 | 95 | 95 |
| S7 | random, CW+SSB | 0 | 42 | 81 | 84 | 94 |
| S7 | clear channel, CW+SSB | 0 | 45 | 90 | 94 | 96 |
| S8 | no interference | 0 | 0 | 59 | 84 | 91 |
| S8 | random, CW+SSB | 0 | 0 | 42 | 79 | 94 |
| S8 | clear channel, CW+SSB | 0 | 0 | 49 | 85 | 95 |

- Rule of thumb: a signal needs to be about one S-unit (6 dB) above the steady noise floor.
- The earlier static table uses AVERAGE noise including crashes, so its SNRs look better than an S-meter comparison would.
- A notch for narrow tones added only 0 to 6 points.

## Correction: DATAC3 is wider than 500 Hz
Measured on 20 generated packets with no extra transmit filter: 547 Hz at -3 dB, 914 Hz at -20 dB, about 1,020 Hz at -26 dB.

Center packet decoded (S/N 12 dB, fading, steady hiss, neighbor on each side, 100 trials each):
| Spacing | Equal neighbors | Neighbors 10 dB stronger |
|---|---|---|
| 500 Hz | 2 | 0 |
| 600 Hz | 97 | 75 |
| 700 Hz | not run | 98 |
| 1,000 Hz | not run | 98 |

(No neighbors: 99.)
- Use about 650 to 700 Hz spacing, so four signals per SSB passband, not five.
- The crowding table above used a 500 Hz grid, so its grid columns understate what a wider grid would do.
- Open issue: it probably does not meet a 500 Hz limit as generated. That limit applies to automatic replies outside the automatic segments. Options: transmit filtering, fewer carriers, or DATAC4 (250 Hz nominal). Check the FCC bandwidth definition.

## Trimmed DATAC3 (early model)
Same symbols, guard time and LDPC packet as DATAC3 (126 bytes), fewer carriers, plus a 12 ms transmit filter. Signal clipped to 5 dB peak-to-average in the model.

| Version | Width by power density, -26 dB | Width by total power, -26 dB | Bit rate | On-air time |
|---|---|---|---|---|
| DATAC3 stock (library output) | 1,021 Hz | 871 Hz | 321 | 3.41 s |
| 9 carriers + filter | 668 Hz | 577 Hz | 321 | 3.41 s |
| 7 carriers + filter | 539 Hz | 465 Hz | 245 | 4.40 s |
| 6 carriers + filter | 477 Hz | 415 Hz | 212 | 5.06 s |
| DATAC4 stock (library output) | 438 Hz | 355 Hz | 87 | 5.17 s + preambles |

- 47 CFR 97.3(a)(8) defines bandwidth by mean power outside the band being 26 dB below mean power within it. The two width columns are two readings of that; six carriers passes both, seven passes only the total-power reading.
- The working modem below supersedes this model.

### Working six-carrier modem (tested)
Built by patching Codec2's datac3: nc=6, np=44, nuwbits=64, bad_uw_errors=18, 113-tap 199.5 Hz transmit filter. Same 126-byte packet, 5.06 s on air, 199 bit/s including preambles (DATAC3 296, DATAC4 80).

Width at -26 dB (power density / total power), with a modeled amplifier:
| | Clean | Peaks at PA limit | Overdriven 3 dB |
|---|---|---|---|
| Six-carrier | 445 / 406 Hz | 496 / 414 Hz | 648 / 510 Hz |
| DATAC3 | 1,020 / 871 Hz | 1,035 / 902 Hz | 1,328 / 1,032 Hz |
| DATAC4 | 438 / 357 Hz | 496 / 406 Hz | 570 / 473 Hz |

SUPERSEDED decode table: it came from a test script with a memory bug and from the first sync settings. Percent decoded, 200 packets per cell, equal AVERAGE power, SNR in 3 kHz:
| | Fade -4 | Fade -2 | Fade 0 | Fade +2 | Fade +4 | Static 0 | Static +3 | Static +6 | Static +9 | Static +12 |
|---|---|---|---|---|---|---|---|---|---|---|
| Six-carrier | 22 | 65 | 84 | 90 | 92 | 56 | 76 | 83 | 88 | 94 |
| DATAC3 | 4 | 32 | 78 | 96 | 98 | 32 | 70 | 82 | 86 | 94 |
| DATAC4 | 83 | 90 | 95 | 98 | 100 | 84 | 90 | 96 | 98 | 99 |

- Static runs include fading; SNR is against the steady floor, and the blanker knew the simulated static level exactly.
- Six-carrier peak-to-average ratio is about 5.0 dB vs 3.8 for DATAC3, so at equal PEAK power it gives up about 1.2 dB.
- Not tested: a real radio, blind wideband detection of this mode.

### Corrected results: the fading stall is fixed (25 Dec 2026)
Cause of the stall: sync, not fading or the error-correcting code. The preamble threshold copied from DATAC3 (0.10) let noise or packet data trigger false locks. A failed check wipes the receive buffer, which can lose the real packet.
Fix: turn on the receive band-pass filter (filtP400S600) and raise timing_mx_thresh to 0.30.

Test script bug, also fixed: audio blocks were passed to the decoder from memory Python had already freed, so results varied from run to run. All decode results before this section used it. For DATAC3 the corrected figures moved by 0 to 6 points. wb.py is fixed, but the wideband, S7/S8, crowding and spacing tests have not been rerun.

Percent decoded, known packet position, equal average power (fade 500 packets per cell, DATAC4 300; static 300, DATAC4 200):
| | Fade -4 | Fade -2 | Fade 0 | Fade +4 | Static 0 | Static +3 | Static +6 | Static +12 |
|---|---|---|---|---|---|---|---|---|
| Six-carrier, first version | 22 | 72 | 91 | 93 | 58 | 79 | 82 | 87 |
| Six-carrier, fixed | 22 | 74 | 95 | 99 | 66 | 87 | 93 | 97 |
| DATAC3 | 5 | 35 | 78 | 98 | 35 | 74 | 88 | 96 |
| DATAC4 | 84 | 91 | 96 | 98 | 87 | 90 | 96 | 100 |

First version at +10 dB fade: 90, DATAC3: 100. Transmit width is unchanged by the fix (406 to 445 Hz clean).

## CPU
Detector: 0.3 to 0.5 of one core for 100 kHz. Decoding: about 0.19 s per candidate, unoptimized Python.

## Not tested
Real recordings, oscillator drift, RTTY/FT8/broadcast interference, contest-level crowding, SDR overload, fountain reassembly.
