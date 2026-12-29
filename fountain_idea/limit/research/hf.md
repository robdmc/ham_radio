# HF channels and existing modems (research track, 2026-12-28)

"Limit" below is the project's: `500*log2(1+6*snr)` bit/s, SNR in 3 kHz. Tags: [S] standard or paper, read;
[M] third-party measurement or simulation; [V] vendor claim; [C] computed here; [U] from background knowledge, not checked.

## 1. Typical HF channel

ITU-R F.1487 [S]: two equal-power, independently Rayleigh-fading paths, Gaussian Doppler spectrum, spread = 2 sigma,
differential delay; no frequency shift in the tests. https://www.itu.int/dms_pubrec/itu-r/rec/f/R-REC-F.1487-0-200005-I!!PDF-E.pdf

| Condition | Delay ms | Doppler spread Hz | Note |
|---|---|---|---|
| Low lat quiet / moderate / disturbed | 0.5 / 2 / 6 | 0.5 / 1.5 / 10 | |
| Mid lat quiet ("good") | 0.5 | 0.1 | former CCIR good |
| Mid lat moderate | 1 | 0.5 | former CCIR moderate |
| Mid lat disturbed | 2 | 1 | the "poor" channel of 110, ITU tables, most modem tests |
| Mid lat disturbed NVIS | 7 | 1 | 40/80 m short skip |
| High lat quiet / moderate / disturbed | 1 / 3 / 7 | 0.5 / 10 / 30 | |

(Former CCIR "poor" = 2 ms, 1.5 Hz, filed under low-latitude moderate.) Occurrence: low lat >4 ms or >3 Hz about 5%
of the time; high lat >5 ms or >25 Hz about 5% [S]. Modem makers label MPG .1 Hz/.5 ms, MPM .5/1, MPP 1/2, MPD 2/4
(codec2's MPP is 0.7 Hz/2 ms; check which a number uses).

**Recommendation for "typical" (my judgement, not a standard's claim):** mid-latitude moderate, 0.5 Hz / 1 ms, as the
headline; quiet (0.1/0.5) and disturbed (1/2) as the bracket; white noise as the reference.
At our symbol length (3.75 ms), 1 ms is 0.27 symbol and 2 ms is 0.53. A 2 ms delay puts spectral nulls 500 Hz apart,
so a 500 Hz signal always has about one null region to live with; at 0.5 ms fading is nearly flat.

Fades of one Rayleigh path, Gaussian spectrum, 20,000 s simulated [C] (flat-fade view; two-path at 500 Hz is milder):

| Spread Hz | below -10 dB (10% of time): mean duration / one every | below -20 dB (1%): duration / every |
|---|---|---|
| 0.1 | 1.85 s / 20 s | 0.59 s / 57 s |
| 0.5 | 0.37 s / 3.9 s | 0.11 s / 11 s |
| 1.0 | 0.19 s / 2.0 s | 0.06 s / 6 s |

Frequency offset and drift:
- Military test requirement: fixed +-75 Hz offset, and a sweep at 3.5 Hz/s between +-75 Hz (110C C.6.3, C.6.4) [S].
  STANAG 4529: +-37.5 Hz, 3.5 Hz/s (search snippet only).
- Ionospheric Doppler shift on mid-latitude F paths: a few tenths of a Hz (search summary of a 1986 backscatter study).
- Station-to-station offset between amateur rigs: not sourced. [U] with 0.5-1 ppm references, about 5-30 Hz at 7-28 MHz
  and drift well under 1 Hz over a message.

Noise: ITU-R P.372 [S]: a mix of atmospheric (lightning, impulsive) and man-made noise; atmospheric matters most on the
low bands. Every modem test above uses white Gaussian noise; no standard HF modem test uses impulsive noise.
Typical received SNR for 100 W stations: **no measured distribution found**. Do not quote one. For scale, the
operating points designers target: codec2 low-SNR data -4 to +5 dB; 110 75-4800 bit/s -6 to +19 dB; FT8 down to -21 dB.

## 2. Capacity of a fading channel

- Transmitter not knowing the channel: **ergodic capacity** = average of log2(1+SNR*|h|^2) over fades and frequency
  (needs a code spanning many fades). A short frame sees only a few fades: **outage capacity** = the rate that the
  realised average supports with probability 1-p. https://commit-web.commit.tu-berlin.de/en/book/ita/chapter/ch13/section/s02

Ergodic Rayleigh / steady channel at the same mean SNR, 500 Hz, our convention [C]:

| SNR (3 kHz) | -15 | -10 | -5 | 0 | +10 |
|---|---|---|---|---|---|
| steady limit, bit/s | 125 | 339 | 767 | 1404 | 2965 |
| fading/steady | 0.94 | 0.88 | 0.84 | 0.83 | 0.87 |
| equivalent SNR loss | about 0.3 dB | 0.7 dB | | 1.8 dB | |

(dB column approximate. Holds for any number of equal Rayleigh paths: each frequency is Rayleigh.)

10th-percentile capacity over a frame (90% of frames can carry at least this), two paths, fraction of steady [C],
2,000 frames from seed 1. Given as -10 / 0 / +10 dB:

| Channel | 2 s | 8 s | 30 s | 120 s |
|---|---|---|---|---|
| quiet .1 Hz .5 ms | .23/.33/.53 | .37/.50/.64 | .56/.64/.74 | .71/.72/.81 |
| moderate .5 Hz 1 ms | .45/.56/.70 | .64/.68/.77 | .75/.76/.83 | .81/.80/.85 |
| disturbed 1 Hz 2 ms | .59/.65/.76 | .73/.74/.82 | .80/.79/.84 | .84/.81/.86 |

Reading: a rateless (keep-sending-until-decoded) scheme pays roughly the ergodic loss (0.3-1.8 dB) once messages span
several fades; a fixed-length frame sized for 90% success pays the outage figure, up to 3-6 dB on quiet channels.

## 3. How close existing modems get

"% limit" = net rate over the 500 Hz limit at the quoted SNR (mean power = PEP, so **optimistic by the PAPR** for
non-constant-envelope modes). "Own BW" = same over the mode's own bandwidth. Criteria differ: not like for like.

| Mode | BW Hz | net bit/s | SNR3k white | SNR3k faded | % limit white (own BW) | % faded | Source |
|---|---|---|---|---|---|---|---|
| FT8 (77 b, 12.6 s) | 50 | 6.1 | -21.6 (50% decode) | -19.4 (1 Hz, 2 ms) | 21 (24) | 13 | [S] QEX |
| FT4 (77 b, 5 s) | 90 | 15.3 | -18.3 | -16.0 | 25 (29) | 15 | [S] QEX |
| JS8 normal | 50 | ~6 | claims -24 in 2.5 kHz | - | not computed | - | [V], beats FT8 by 3 dB, doubt it |
| Olivia 8/250 | 250 | 14.6 | -14.8 | - | 11 (12) | - | hobby table, criterion unknown |
| Olivia 16/500 | 500 | 19.5 | -13.8 | - | 12 | - | same |
| MFSK16, PSK31 | 316, 31 | 31, 31 (uncoded) | no solid figure found | - | - | - | - |
| FreeDV datac0 | 500 | 291 x .70 | - | 0 (MPP) | - | 15 | [V/dev test] |
| FreeDV datac3 | 500 | 321 x .74 | - | 0 (MPP) | - | 17 (12 after 3.4 dB PAPR) | [dev test] |
| FreeDV datac4 | 250 | 87 x .90 | - | -4 (MPP) | - | 9 (own 12) | [dev test] |
| 110D WID0-2 (3 kHz) | 3000 | 75/150/300 | -6/-3/0 (BER 1e-5) | -1/3/5 (poor) | own 8/9/10 | own 3/3/5 | [S] minimum requirement |
| 110D WID3-5 | 3000 | 600/1200/1600 | 3/5/6 | 7/10/11 | own 13/19/- | own 8/12/- | [S] |
| 110D WID6-7 (= 110C 3200, 4800) | 3000 | 3200/4800 | 9/13 | 14/19 | own 34/37 | own 23/25 | [S] |
| VARA HF 500 | 500 | ARQ: 67 / 427 / 787 | 0 / 10 / 15 | MPP 10: 213 | 5 / 14 / 21 | 7 at 10 dB | [M] read off Winlink graphs |
| PACTOR 2 | 500 | ARQ: 160 / 320 | 0 / 5 | MPP 0: 87 | 11 / 15 | 6 | [M] same |
| ARDOP 500 | 500 | ARQ: ~270 | 10 | - | 9 | - | [M] same |
| PACTOR 3 (2.2 kHz) | 2200 | >2700 max | - | - | - | - | [V]; in graphs beats VARA 2300 below ~17 dB |
| PACTOR 4 (2.4 kHz) | 2400 | 5512 max at ~+17 | holds link at -19 | - | ~35-40 own BW at the top [C] | - | [V]; best in [M] tests |

STANAG 4285: no required-SNR figures retrieved. STANAG 4539's waveforms match 110 App C (3200+) [U].
110 figures are pass/fail ceilings; fielded modems beat them by an unstated margin.

**Against these, the project's white-noise figures (CONTEXT.md: 48-49% of limit at -15 to -9 dB, 40% at -3, 128 bytes)
are already above everything published here.** Caveats: theirs include sync/acquisition and fixed frame lengths
and, for ARQ modems, turnaround; ours is one-way rateless with a known start.

Sources: QEX paper https://wsjt.sourceforge.io/FT4_FT8_QEX.pdf ; codec2 https://github.com/drowe67/codec2/blob/main/README_data.md ;
110C https://www.sigidwiki.com/images/c/c8/MIL-STD-188_110C_CHG_NOTICE-1.pdf ; Winlink/IONOS tests (simulator built by
Winlink team members) https://winlink.org/sites/default/files/downloads/a_winlink_digital_mode_performance_comparison_based_on_the_ionis_sim_hf_vhf_channel_simulator_-_november_2_2020_0.pdf ;
PACTOR 4 http://www.pactor.com/Pactor4.pdf ; JS8 https://scarcs.ca/_export/xhtml/links/js8 ; Olivia https://g7vrd.co.uk/olivia
ITU-R F.339-8 Table 3 (110 App C style: 3200 at 43 dB-Hz = 8 dB in 3 kHz white, 48-49 = 13-14 faded) agrees.

## 4. Peak power (equal PEP: a signal with PAPR X dB loses X dB of SNR)

| Signal | PAPR | Basis |
|---|---|---|
| FT8, FT4, JS8, MFSK, ours | 0 dB | constant envelope [S] (Olivia near 0 [U]) |
| PSK31 | 1.3 dB random data (3 dB while idling on reversals) | [C] |
| 8PSK serial tone, root-raised-cosine .35 | 3.9 dB max (3.3 at 99.9%) | [C]; 110 pulse not fixed |
| PACTOR 4 | < 4 dB | [V] |
| FreeDV OFDM data, clipped | ~3.4 dB; clipping gains 3-4 dB SNR at fixed PEP | [dev doc] |
| Unclipped OFDM, many carriers | up to ~12 dB at 16 carriers before clipping | patent text |

The table in section 3 uses each source's mean-power SNR. At equal PEP, 3.4 dB off takes datac3 from 17% to 12%.

## 5. Known symbols and tracking

- 110 serial tone (A/B), share known [S Table XV]: 75 bit/s 0% (Walsh orthogonal, 32 symbols per 2 bits);
  150-1200: 20 unknown + 20 known = 50%; 2400: 32+16 = 33%. Short probe cycle (16.7 ms at 2400 Bd) to track fast
  fading with an equaliser.
- 110C App C (3200+): 256 data + 31 known = 11%, plus a reinserted preamble every 72 frames for late entry and
  Doppler removal [S]. It tracks more slowly and needs a better channel.
- 110D low rates use Walsh or heavily repeated BPSK with mini-probes; table D-XXI. STANAG 4285: about half known [U].
- Interleavers: 0 / 0.6 / 4.8 s (110 serial) [S].
- Weak-signal modes: no periodic probes. FT8 has 21 of 79 symbols as three Costas sync arrays (27%), detects over 1-3
  symbols non-coherently, and after a decode rebuilds the signal to estimate the complex channel gain (used for
  subtraction) [S QEX]. FreeDV uses OFDM pilots plus pre- and postambles.
- Decoder-aided estimation on HF: **no quantified HF result retrieved.** Found: turbo equalisation work for 110/4539
  (Norwegian FFI report, not read) https://publications.ffi.no/en/component/jcar/asset/dspace:3087/04-02726.pdf ;
  turbo receiver re-estimating the channel from confident decisions (patent US 7548598). [U] In the wider literature,
  iterative (turbo) channel estimation typically lets pilot share drop by about half at equal performance.

## 6. Design lessons

1. Span fades. Coherence time is very roughly 1/(2*spread): seconds on quiet channels. [C, section 2] 8 s frames on a
   quiet channel still lose half the capacity at the 10th percentile; 30-120 s does not.
2. Rateless / incremental redundancy is the natural HF answer: it converts outage into airtime. ARQ modems instead
   use short interleavers and adapt rate, because turnaround is slow (E. Johnson, "Interactions among ionosphere
   propagation, HF modems and data protocols": search summary only, the download failed).
3. Spread everything across time: any early-decodable prefix should already sample the whole fading pattern;
   known symbols and sync both at the start and spread through (codec2: pre+postamble, miss 0.1 -> 0.01).
4. Frequency diversity inside 500 Hz exists only at delays near 2 ms; at 0.5 ms the band fades together, so time is
   the only diversity. Antenna/frequency diversity is outside this modem's scope.
5. Track the channel at a rate of several times the spread: at 1 Hz spread, a probe or estimate every 0.1-0.2 s is
   ample (our 5 known per ~40 symbols is every ~0.17 s); at 0.1 Hz the known share is mostly wasted.
6. Peak power favours constant envelope by 3-4 dB over linear single-carrier or clipped OFDM at low SNR.
7. Test on F.1487 mid-latitude quiet, moderate, disturbed with many fades per point (F.1487 asks for
   3000/spread seconds, e.g. 6,000 s at 0.5 Hz).
