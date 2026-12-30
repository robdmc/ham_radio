<!-- dnote log. Append-only; written only by `notes checkpoint`, queried only through
`notes search` / `notes show` / `notes recent`. Every entry opens with a dnote sentinel comment
carrying its id and metadata, then a generated `##` heading, then free markdown. Never edit an
entry: a revision is a new entry with `supersedes`. -->

<!-- dnote:entry 2026-12-25.69866866
timestamp: 2026-12-25T14:24:26-05:00
parent_commit: "359956d"
headline: "enrolled in dnote from the claude.ai HF handoff bundle"
-->
## 2026-12-25.69866866 · enrolled in dnote from the claude.ai HF handoff bundle · 359956d

Project enrolled, starting from the claude.ai handoff bundle now in `handoff/`. Everything so far is simulation: nothing has been transmitted, and there is no fountain layer, network, server or client code.

Checked on import: the raw F_*.json files reproduce the decode table in HANDOFF.md section 4 (six-carrier fixed: 95% at 0 dB fade, 99% at +4 dB). No bundle code was run.

Noticed by reading, not by running:
- The code targets Linux. `build.sh` and the commands in HANDOFF.md expect `libcodec2.so`, while a macOS build normally produces a `.dylib`.
- `six/compare.py` and `sim/spacing.py` start a multiprocessing Pool with no `__main__` guard, which fails under macOS's default spawn method. Use Linux or a container, or adapt them first.
- `sim/wb.py` is hard-wired to DATAC3 packet sizes, so it can't test six-carrier yet.

refs: handoff/HANDOFF.md · handoff/docs/wideband-datac3-findings.md · handoff/sim/wb.py:decode · ground rules `suspect wideband results`, `settled vs proposed`

<!-- dnote:entry 2026-12-25.72886586
timestamp: 2026-12-25T15:14:46-05:00
marker: finding
parent_commit: "e88af50"
headline: "public UberSDR receivers stream up to 192 kHz IQ, wide enough to test on real bands"
-->
## 2026-12-25.72886586 · [finding] · public UberSDR receivers stream up to 192 kHz IQ, wide enough to test on real bands · e88af50

Public UberSDR receivers stream raw IQ over the internet at up to 192 kHz (384 kHz on one), free and without an account, so the whole-band idea can be tested on real spectrum without owning an SDR.

As of 2026-12-25 the directory listed 81 receivers: all offer 48 kHz, 8 offer 96, 4 offer 192. K3GMQ (Buckingham, PA) is the only US one at 192 kHz; DIG647 (Germany) offers 384. KiwiSDR, which the ham_game project uses, gives 12 kHz of IQ (20.25 on some).

- 48 kHz covers any one US automatic segment except 10 m (28.120-28.189).
- Volunteers run these: keep to one or two streams per receiver.
- 48 kHz IQ takes about 0.7 GB per stream per hour, 192 kHz about 2.8.
- The recorder is a Go program with its own compression, so we build it rather than reimplement it.

refs: explore/setup.sh · explore/survey.sh · explore/bands.py:receivers · https://instances.ubersdr.org/api/instances

<!-- dnote:entry 2026-12-25.72887251
timestamp: 2026-12-25T15:14:47-05:00
marker: finding
parent_commit: "e88af50"
headline: "40 m is open all day at K3GMQ, 20 m by day, 80 m overnight"
-->
## 2026-12-25.72887251 · [finding] · 40 m is open all day at K3GMQ, 20 m by day, 80 m overnight · e88af50

At K3GMQ (Pennsylvania), 40 m is strong at every hour, 20 m leads from about 9 am to 4 pm EST, and 80 m joins 40 m overnight. 15 m and 17 m are usable around midday; 10, 12 and 60 m were mostly weak.

Measured as the receiver's own ft8_snr figure, hourly medians over 2026-12-20 to 12-24. It shows signals reaching that receiver, not that any particular path is open, and it is one winter week at one site.

UberSDR receivers keep this history themselves in 10-minute steps, so conditions for any past day can be looked up without recording. All nine US automatic segments in explore/bands.py were checked against 47 CFR 97.221(b).

refs: explore/bands.py:day · explore/bands.py:AUTO

<!-- dnote:entry 2026-12-25.72887840
timestamp: 2026-12-25T15:14:47-05:00
marker: finding
parent_commit: "e88af50"
headline: "blind sync search finds real FT8, FT4 and WSPR across 192 kHz"
-->
## 2026-12-25.72887840 · [finding] · blind sync search finds real FT8, FT4 and WSPR across 192 kHz · e88af50

Blind sync-pattern search works on real, crowded bands. In 2 minutes of 192 kHz on 40 m and 20 m (K3GMQ, 2026-12-25 19:42 UTC), told nothing about the usual frequencies:

| Mode | Found | Confirmed by WSJT-X | Decoded by WSJT-X, missed by search |
|---|---|---|---|
| FT8 | 476 | 409 | 165 |
| FT4 | 88 | 88 | 58 |
| WSPR | 11 | 11 | 12 |

It also found 7 confirmed FT8 transmissions away from the usual frequency, near 7.047 and 7.051 MHz. The misses are expected: WSJT-X subtracts strong signals and looks again, and this search does not. WSJT-X was only run around blind hits, so signals elsewhere could be uncounted.

Why these modes: they are always on the air, so they test the method where real Codec2 traffic is too rare to.

refs: explore/identify.py:find_ft · explore/identify.py:verify

<!-- dnote:entry 2026-12-25.72888419
timestamp: 2026-12-25T15:14:48-05:00
marker: finding
parent_commit: "e88af50"
headline: "blind DATAC3/DATAC4 detection holds up in real band noise with fading (20 m, preliminary)"
-->
## 2026-12-25.72888419 · [finding] · blind DATAC3/DATAC4 detection holds up in real band noise with fading (20 m, preliminary) · e88af50

Added to real band recordings, stock DATAC3 and DATAC4 packets are nearly always found blind, and with HF fading DATAC4 decodes about 95% at 0 dB SNR while DATAC3 needs 3 to 6 dB.

20 m, 10 minutes of 48 kHz per receiver, two-path 2 ms / 1 Hz fading, 60 packets per cell, decoded:

| Receiver | Mode | 0 dB | +3 | +6 | +10 |
|---|---|---|---|---|---|
| EA8-DF4UE | DATAC3 | 41 | 59 | 60 | 59 |
| EA8-DF4UE | DATAC4 | 57 | 59 | 60 | 60 |
| K1JFJ | DATAC3 | 20 | 47 | 58 | 60 |
| K1JFJ | DATAC4 | 55 | 58 | 59 | 60 |

Without fading at +3 dB across 192 kHz of 40 m and 20 m, all six stock modes: 143 of 144 found, 132 decoded.

- SNR here is in 3 kHz against the band's median noise, so it is not the same reference as the handoff tables.
- Choosing a clear channel made no visible difference in these two recordings; random spots did as well.
- Preliminary: a survey of 80, 40, 30, 17, 15 and 10 m was still running when this was written.

refs: explore/datac.py:inject · explore/survey.sh · ground rule `SNR`

<!-- dnote:entry 2026-12-25.72888902
timestamp: 2026-12-25T15:14:48-05:00
marker: finding
parent_commit: "e88af50"
headline: "no real Codec2 data packets heard so far; almost nobody is transmitting"
-->
## 2026-12-25.72888902 · [finding] · no real Codec2 data packets heard so far; almost nobody is transmitting · e88af50

No real Codec2 data packet has been heard yet. Searched on 2026-12-25: 2 minutes of 192 kHz on 40 m and 20 m, then the first 10 minutes of 48 kHz on 20 m (two receivers) and 17 m. The rest of the 30-minute, seven-band survey was still being searched when this was written.

The likely reason is lack of traffic, not a detector fault: added packets are found reliably, and FreeDATA's public station list showed one station throughout, OH2JRB in Finland on 7.053 MHz, beacon off. Catching a real one probably takes many hours.

Where to listen, from FreeDATA's own frequency menu (USB dial): 7.053, 14.093, 18.106, 21.093, 24.908, 28.093 MHz.

WSJT-X does not include these modes. The only proof accepted is Codec2 decoding the packet with a valid checksum.

refs: explore/datac.py · explore/survey.sh · https://api.freedata.app/explorer.php

<!-- dnote:entry 2026-12-25.72889399
timestamp: 2026-12-25T15:14:49-05:00
marker: finding
parent_commit: "e88af50"
headline: "six-mode 192 kHz Codec2 search beats real time on an M1 Pro"
-->
## 2026-12-25.72889399 · [finding] · six-mode 192 kHz Codec2 search beats real time on an M1 Pro · e88af50

Searching 192 kHz for all six stock Codec2 data modes now runs about 1.6 times faster than real time on an M1 Pro (19 s for 30 s, down from 39), and about 5 times faster for DATAC3 and DATAC4 alone. Detection did not drop: 36 of 36 test packets found, 34 decoded, before and after.

What mattered:
- DATAC0 and DATAC3 have identical preambles, so one search serves both.
- DATAC1 is about 60% of the search math because it is wide.
- A loose first pass plus an exact second look is needed. A faster grid alone lost a real packet: signals between grid points weaken enough to miss the threshold.
- False hits cost a full Codec2 decode each, about 0.13 s.
- Not all cores are used: about 3.5 of 8 on average. A quick GPU test ran the FFTs about 5 times faster than one CPU thread; not adopted.

Stock Codec2 builds natively on macOS, so Linux is not required for it. Gotcha: this machine's CC variable names a gcc that isn't installed, which makes cmake fail; setup.sh sets the compiler itself.

refs: explore/datac.py:detect · explore/datac.py:confirm · explore/setup.sh

<!-- dnote:entry 2026-12-25.72889845
timestamp: 2026-12-25T15:14:49-05:00
marker: decision
parent_commit: "e88af50"
headline: "target is a real-time decoder on modest hardware; explore/ stays experimental"
-->
## 2026-12-25.72889845 · [decision] · target is a real-time decoder on modest hardware; explore/ stays experimental · e88af50

The target is a decoder that comfortably runs in real time on modest hardware. The Python tools in explore/ are for experiments only and are fast enough as they are; no more tuning for its own sake.

Why: Rob's call on 2026-12-25, after the experimental decoder passed real time on a laptop. Rejected for now: spreading work across processes or moving to the GPU, which would speed up this version without helping a small computer.

What it implies, as proposals Rob has not confirmed: search few modes (DATAC3 and DATAC4, not DATAC1), listen to one narrow segment rather than a whole band, and perhaps have the network send replies in agreed slots or channels, which gives up some of the "transmit anywhere" ideal. A guess, untested: a Raspberry Pi 5 could handle DATAC3 and DATAC4 across 48 kHz on about one core.

refs: explore/datac.py · handoff/HANDOFF.md section 2 · ground rule `settled vs proposed`

<!-- dnote:entry 2026-12-25.73975156
timestamp: 2026-12-25T15:32:55-05:00
marker: finding
parent_commit: "677a65e"
headline: "blind DATAC3/DATAC4 finds 99% of packets on 7 real bands; clear channels matter on busy ones"
supersedes: ["2026-12-25.72888419"]
-->
## 2026-12-25.73975156 · [finding] · blind DATAC3/DATAC4 finds 99% of packets on 7 real bands; clear channels matter on busy ones · 677a65e

Across seven real bands with HF fading, 99% of added stock packets were found blind, and picking a clear channel is worth more than extra signal on busy bands. This replaces the 20 m-only result and overturns its note that clear channels made no difference.

Nine 10-minute, 48 kHz recordings (80, 40, 30, 20, 17, 15, 10 m), 2026-12-25 19:57 UTC, two-path 2 ms / 1 Hz fading. Percent decoded, 270 packets per cell:

| Mode | Channel | 0 dB | +3 | +6 | +10 |
|---|---|---|---|---|---|
| DATAC3 | random | 65 | 90 | 89 | 96 |
| DATAC3 | clear | 72 | 93 | 99 | 100 |
| DATAC4 | random | 90 | 94 | 96 | 98 |
| DATAC4 | clear | 96 | 99 | 99 | 100 |

- Biggest gap: 80 m at Wessex, DATAC3 at +6 dB, 17 of 30 random against 29 of 30 clear. 17 m and 40 m at K3FEF also gained. On quiet bands the two were alike.
- "Clear" means among the quietest fifth over the previous 2 s, judged at the receiver. A sender elsewhere may not hear the same thing.
- Worst case was DATAC3 at 0 dB at K1JFJ on 20 m, 20 of 60. Not explained.
- Not covered: frequency drift, two of our own signals colliding, night on 20 m and above.

refs: explore/datac.py:inject · explore/survey.sh · ground rule `SNR`

<!-- dnote:entry 2026-12-25.73975462
timestamp: 2026-12-25T15:32:55-05:00
marker: finding
parent_commit: "677a65e"
headline: "no real Codec2 data packets in 4.5 receiver-hours on 7 bands"
supersedes: ["2026-12-25.72888902"]
-->
## 2026-12-25.73975462 · [finding] · no real Codec2 data packets in 4.5 receiver-hours on 7 bands · 677a65e

No real Codec2 data packet was heard in 4.5 receiver-hours across seven bands. This completes the survey that was still running in the superseded entry.

Searched 30 minutes from 2026-12-25 19:57 UTC on nine 48 kHz streams (80, 40 x2, 30, 20 x2, 17, 15, 10 m) for DATAC0, 3, 4, 13 and 14. DATAC1 was left out for speed, and 12 m was not recorded. The false hits all failed the checksum, so there were no false packets either.

FreeDATA listed one station the whole time, OH2JRB on 7.053 MHz with its beacon off; S55HH in Slovenia was recording that frequency. So the result says traffic is rare, not that detection fails: in the same recordings 99% of added packets were found.

DATAC13 produces the most false hits, up to about 1,300 in 10 minutes at K1JFJ, and those decode attempts took longer than the search itself.

refs: explore/survey.sh · explore/datac.py

<!-- dnote:entry 2026-12-25.74535163
timestamp: 2026-12-25T15:42:15-05:00
marker: finding
parent_commit: "bdfad27"
headline: "DATAC3 lives on mainly in Mercury, with 6 HF gateway operators; FreeDATA dropped it"
-->
## 2026-12-25.74535163 · [finding] · DATAC3 lives on mainly in Mercury, with 6 HF gateway operators; FreeDATA dropped it · bdfad27

DATAC3 is still in use on the air, but mainly inside Mercury, which few stations run. FreeDATA, assumed earlier to be the main user, has replaced it with its own 500 Hz mode (data_ofdm_500), so FreeDATA traffic is no yardstick for DATAC3.

As of 2026-12-25:
- Winlink's public list shows 6 HF gateway operators on Mercury (10 channels), against VARA 359, ARDOP 156 and PACTOR 139.
- Mercury's datac3 and datac4 settings are identical to stock Codec2 (compared at Mercury b9bfd10). No Mercury signal has been decoded yet, so compatibility on the air is unproven.
- DATAC3 is one of about eight speeds, used only in middling conditions. Control frames normally use DATAC16, Mercury's own mode, so DATAC16 is the better thing to hunt for.
- Gateways transmit when called. The optional beacon is off by default and uses DATAC16.
- FreeDATA's speed ladder is now datac4, data_ofdm_500, datac1, data_ofdm_2438.

That DATAC3 is rare on the air is inferred from station counts; no measurement of actual use was found.

Low use by others does not count against DATAC3 for this project, since the network would run both ends. It only means testing needs our own signal.

refs: explore/bands.py:gateways · https://github.com/Rhizomatica/mercury docs/MODES.md, docs/GATEWAY-BEACON.md · https://github.com/DJ2LS/FreeDATA freedata_server/arq_session.py

<!-- dnote:entry 2026-12-25.74535443
timestamp: 2026-12-25T15:42:15-05:00
marker: finding
parent_commit: "bdfad27"
headline: "7-band survey: no stock DATAC packets, but Mercury and FreeDATA modes were not searched"
supersedes: ["2026-12-25.73975462"]
-->
## 2026-12-25.74535443 · [finding] · 7-band survey: no stock DATAC packets, but Mercury and FreeDATA modes were not searched · bdfad27

The empty survey now has a better explanation, and a smaller claim: it shows no stock DATAC0, 3, 4, 13 or 14 packets, not an absence of Codec2-family traffic. The counts in the superseded entry stand.

What changed: it blamed the lack of listed FreeDATA stations, but FreeDATA no longer sends DATAC3, and the detector does not look for FreeDATA's or Mercury's own modes. Mercury sessions rely on DATAC16, so one could have gone by unnoticed unless it used DATAC3 or DATAC4.

We were tuned to the right places: 8 of the 10 listed Mercury channels fell inside the 30-minute recordings. It was also 30 minutes on Christmas Day, which may not be typical.

A better hunt would add DATAC16 to the detector and watch the Mercury channels for several hours.

refs: explore/datac.py:MODES · explore/bands.py:gateways · explore/survey.sh

<!-- dnote:entry 2026-12-25.74535732
timestamp: 2026-12-25T15:42:15-05:00
marker: finding
parent_commit: "bdfad27"
headline: "FT8/FT4/WSPR search was blind in frequency, but used the clock for timing"
supersedes: ["2026-12-25.72887840"]
-->
## 2026-12-25.74535732 · [finding] · FT8/FT4/WSPR search was blind in frequency, but used the clock for timing · bdfad27

The FT8, FT4 and WSPR search was blind in frequency but not in time. It used the clock: these modes start on fixed UTC slots (15 s, 7.5 s, 2 min) and only starts within about 3 s of a slot were searched. The counts in the superseded entry stand; its silence about timing did not.

So this result shows that finding unknown frequencies in a crowded real band works. It does not show that finding unknown start times works on real transmissions. Only the added DATAC packets test that, because explore/datac.py searches every moment and every frequency.

Misses are also undercounted: WSJT-X ran only in windows around blind hits.

refs: explore/identify.py:find_ft · explore/identify.py:verify

<!-- dnote:entry 2026-12-25.74536018
timestamp: 2026-12-25T15:42:16-05:00
marker: finding
parent_commit: "bdfad27"
headline: "full-band 40 m blind test: 192 of 200 faded packets found, 171 decoded"
-->
## 2026-12-25.74536018 · [finding] · full-band 40 m blind test: 192 of 200 faded packets found, 171 decoded · bdfad27

With no hint of time, frequency, strength or count, the detector found 192 of 200 faded packets spread over nearly the whole 40 m recording (about 7.010 to 7.182 MHz) and decoded 171. The packets were simulated and added to a real 125 s recording from K3GMQ, on top of whatever was there.

Decoded, 25 per cell:

| Mode | 0 dB | +3 | +6 | +10 | Found |
|---|---|---|---|---|---|
| DATAC3 | 17 | 20 | 23 | 21 | 95 of 100 |
| DATAC4 | 18 | 24 | 23 | 25 | 97 of 100 |

It took 23 s for 125 s of recording. The seven-band survey covered only 7.036-7.084 on 40 m, so this is the full-band evidence. Random contents must come back exactly to count as decoded.

What the detector does know: the fixed start and end patterns of each mode. What makes the test easier than real life: ideal transmitters with no drift or clock error, one fading model, a saved recording, and added packets kept off each other. The missing proof is one real DATAC3 or DATAC4 transmission over a real path.

refs: explore/datac.py:detect · explore/datac.py:inject · 2026-12-25.73975156

<!-- dnote:entry 2026-12-25.80696468
timestamp: 2026-12-25T17:24:56-05:00
marker: finding
parent_commit: "0a3b722"
headline: "Data2G heard once in the survey: K7EK calling WC9P on 30 m; other bands empty"
-->
## 2026-12-25.80696468 · [finding] · Data2G heard once in the survey: K7EK calling WC9P on 30 m; other bands empty · 0a3b722

Real Data2G is in the 2026-12-25 survey recordings: K7EK calling WC9P on 30 m, about 10.1485 MHz at receiver N3NYN, 20:21:17, 20:21:31 and 20:24:02 UTC. All three calls passed the checksum with the same session number, at -10.7 to -12.6 dB by Data2G's own reading, in slow tone modes of the 1.0 beta. No reply decoded. Nothing confirmed on 80, 40, 20, 17, 15 or 10 m.

Covers 27 ten-minute recordings plus two 125 s wide ones: about 30 minutes of one afternoon, so no measure of how widely Data2G is used. It says nothing about how it compares with DATAC3.

Sensitivity: of 31 known faded bursts added at 6 dB, 25 to 27 decoded on each of three recordings. The widest 16QAM mode and a few others were missed repeatedly.

Gotchas:
- Data2G 0.6.x and 1.0 beta use different signals on the air, so both receivers are needed.
- Its receiver only looks 150 Hz either side of its centre. Tiling it over 48 kHz would take about 14 h for this set; correlating for the openings first takes about 90 s per ten minutes.
- Openings up to 0.64 s need finer frequency steps (1.5 Hz) and longer block overlap than DATAC3 does.

NOT RETESTED: the results came from scratch scripts. explore/data2g.py, data2g_bursts.py, the Data2G part of setup.sh and the changed datac.detect are a tidied version committed at the user's request without a test run.

refs: explore/data2g.py · explore/data2g_bursts.py · explore/setup.sh · explore/datac.py:detect · 2026-12-25.74535443

<!-- dnote:entry 2026-12-25.80696753
timestamp: 2026-12-25T17:24:56-05:00
marker: finding
parent_commit: "0a3b722"
headline: "VARA's edge is speed range on strong signals; Data2G looks the better open candidate"
-->
## 2026-12-25.80696753 · [finding] · VARA's edge is speed range on strong signals; Data2G looks the better open candidate · 0a3b722

VARA is closed but reverse engineered, and its edge over Codec2 is a wide range of speeds on strong signals, not better error correction. The better candidate for this project, if it moves beyond Codec2, looks like Data2G. That is Claude's recommendation; the user has not decided.

- VARA: 2018 spec is only an outline. vara-by-ear (MIT) decodes it from audio; XARA was a compatible modem, withdrawn by its author, with copies remaining. The VARA author can break compatibility and briefly did in November 2026.
- VARA 500 Hz: 13 levels, 18 to 1543 bit/s, FSK to 32QAM, turbo code rate 1/3 to 5/6, 9 dB peak-to-average (author's figure). DATAC3: QPSK, LDPC 1/2, 321 bit/s, about 3.8 dB (handoff).
- No evidence that hams abandoned Codec2 for VARA; VARA was established first.
- hf-modem-bench (independent, wide modes, fading, S:N measured): VARA about twice Mercury on strong signals, roughly level near 0 dB; Data2G about 2 to 3 times VARA. Data2G's 500 Hz advantage over VARA comes only from its own author's simulation.
- Data2G: open spec and code, 500 Hz limit, broadcast mode, no fountain code found.

Open: DATAC3 against Data2G's 500 Hz modes on the same recordings, same fading, equal peak power. Not run in this session.

Caution: vara-native's protocol notes derive partly from VARA's own data files, so they are not a clean-room source.

refs: https://github.com/jjones9527/hf-modem-bench docs/results/7-fading.md · https://github.com/arodland/Data2G docs/speedtests/vara-500.md · https://github.com/whatthebaud/vara-by-ear · https://github.com/cybermaksx/vara-native doc/protocol.md · handoff/HANDOFF.md

<!-- dnote:entry 2026-12-26.14154907
timestamp: 2026-12-25T22:55:54-05:00
marker: finding
parent_commit: "7d5cc41"
headline: "VARA heard in the recordings: 187 data frames, mostly 20 m and 80 m, all at slow speeds"
-->
## 2026-12-26.14154907 · [finding] · VARA heard in the recordings: 187 data frames, mostly 20 m and 80 m, all at slow speeds · 7d5cc41

VARA is in our recordings, unlike Codec2: a blind search of all 29 (seven bands, 25 December 2026) found 187 data frames with passing checksums and about 405 control signals.

| band | data | control |
|---|---|---|
| 20 m | 154 | 249 |
| 80 m | 27 | 130 |
| 40 m | 4 | 25 |
| 15 m | 1 | 1 |
| 30 m | 1 | 0 |
| 17, 10 m | 0 | 0 |

- One 20 m receiver (K1JFJ) heard 148 of the 187, so the counts reflect receiver location as much as band use.
- Traffic was slow: only levels 500/1-6, 500/15 and 2300/1-2, mostly 10-60 bit/s, never above about 265. No higher level confirmed. Some of it was VarAC calling.
- The lone 30 m frame has no control signal to back it up. Expected false checksum passes across the whole search: well under 1.
- The first nine tone searches used older, looser control thresholds, so control counts are not perfectly uniform.
- Not proof of absence at high speed: in a test with added frames, the search missed most of the top QAM levels (500/12, 500/16, 2300/15-17, 2750/15-17) even at 20 dB.

The recordings and hit lists are temporary and not in git; hit lists contain other people's traffic, so do not commit them.

refs: explore/vara.py:search · 2026-12-25.74535443 · 2026-12-25.80696468

<!-- dnote:entry 2026-12-26.14155215
timestamp: 2026-12-25T22:55:55-05:00
marker: finding
parent_commit: "7d5cc41"
headline: "VARA 500 Hz modestly beats DATAC3 on weak signals, about even on peak power, twice as fast when strong"
-->
## 2026-12-26.14155215 · [finding] · VARA 500 Hz modestly beats DATAC3 on weak signals, about even on peak power, twice as fast when strong · 7d5cc41

On weak signals VARA 500 Hz is modestly better than DATAC3 for the same average power, and about even if the radio is limited by peak power. On strong signals it carries about twice as much: roughly 510-630 bit/s against 275 at 10 dB.

Percent decoded, 72 frames per figure, nine real recordings on seven bands, simulated fading (two paths, 2 ms, 1 Hz):

| mode | bytes | airtime | peak | -3 | 0 | 3 | 10 dB |
|---|---|---|---|---|---|---|---|
| DATAC4 | 54 | 5.4 s | 3.9 dB | 85 | 92 | 92 | 96 |
| VARA 5 | 90 | 4.2 s | 1.5 dB | 69 | 92 | 93 | 94 |
| DATAC3 | 126 | 3.4 s | 4.1 dB | 18 | 62 | 76 | 93 |
| VARA 6 | 132 | 4.0 s | 5.6 dB | 46 | 81 | 90 | 93 |
| VARA 8 | 260 | 3.6 s | - | 3 | 11 | 51 | 88 |

- Level 6 needs about 2 dB less average power than DATAC3, but peaks about 1.5 dB higher.
- Level 5 is the sturdy option: far better than DATAC3 below 3 dB, with low peaks.

Limits: place known to about 5 Hz and 5 ms, so this is decoding, not finding. VARA's lead-in and replies are left out. Our receiver may be weaker than the real program. Data2G was not in this comparison. The user has not chosen a modulation.

refs: explore/compare.py · explore/datac.py:fade · 2026-12-25.80696753

<!-- dnote:entry 2026-12-26.14155499
timestamp: 2026-12-25T22:55:55-05:00
marker: finding
parent_commit: "7d5cc41"
headline: "blind VARA search of 48 kHz beats real time on an M1 Pro, all 51 levels"
-->
## 2026-12-26.14155499 · [finding] · blind VARA search of 48 kHz beats real time on an M1 Pro, all 51 levels · 7d5cc41

One blind search covers every frequency and start time for all 51 VARA levels in about 4 minutes per 10-minute, 48 kHz recording on the M1 Pro. The tone signals alone take 1-2 minutes. This is an experiment, not the modest-hardware decoder.

Why it is fast: one shared spectrum per symbol length, scored against patterns VARA always sends (24 pilot tones in tone frames, repeated cells in phase frames), so cost barely depends on channel count. Control signals carry no checksum; they are confirmed by looking up which of the generator's 2^24 states could produce the tones. That check was the bottleneck until it became a sorted lookup index.

Checks:
- All 51 levels round-trip through our own test encoder.
- Real off-air samples from vara-by-ear decode with passing checksums.
- 102 faded frames added to a 40 m recording: all tone and nearly all phase frames found and decoded at 6 dB, nearly all levels at 20 dB except the highest QAM; no false checksum passes. Run before the final control-threshold changes; the data-frame search did not change after it.

Source: written from reading vara-by-ear (MIT), with two seed numbers from XARA's MIT source. No VARA file used. Building an existing Rust receiver was blocked in this session, so there is no comparison against another decoder.

refs: explore/vara.py:search, scan_tones, scan_repeats, find_state, inject · 2026-12-25.72889845

<!-- dnote:entry 2026-12-26.14155787
timestamp: 2026-12-25T22:55:55-05:00
marker: finding
parent_commit: "7d5cc41"
headline: "a VARA-compatible modem looks legally possible; no patent found in one search"
-->
## 2026-12-26.14155787 · [finding] · a VARA-compatible modem looks legally possible; no patent found in one search · 7d5cc41

Writing our own software that speaks VARA's on-air signal looks legally possible, but this is a reading from one search, not legal advice.

- No patent on VARA's modulation turned up. One search is not a clearance.
- What is protected: VARA's code, its data tables, its license terms and its name. Its license reportedly forbids reverse engineering, which matters to anyone who installed it.
- The practical risk is compatibility: the author can change the signal, and briefly did in November 2026 (4.9.1, reversed in 4.9.3).
- Safe habit here: work from audio-derived sources such as vara-by-ear, not from vara-native's notes, which partly derive from VARA's own files.

refs: explore/vara.py docstring · 2026-12-25.80696753

<!-- dnote:entry 2026-12-26.14869604
timestamp: 2026-12-25T23:07:49-05:00
marker: finding
parent_commit: "b7a9515"
headline: "Data2G matches VARA 500 Hz at equal average power, carries 20-75% more at equal peak power"
-->
## 2026-12-26.14869604 · [finding] · Data2G matches VARA 500 Hz at equal average power, carries 20-75% more at equal peak power · b7a9515

Data2G 1.0 and VARA 500 Hz carry about the same at equal average power. At equal peak power, which is what limits most SSB transmitters, Data2G carries roughly 20-75% more from 3 dB up and ties at 0 dB.

Useful bit/s, best 500 Hz mode at each level, nine real recordings, two-path 1 Hz fading, 72 frames per mode and level:

| SNR | avg: DATAC3 | VARA | Data2G | peak: DATAC3 | VARA | Data2G |
|---|---|---|---|---|---|---|
| -6 | 12 | 55 | 70 | | | |
| 0 | 185 | 213 | 207 | 38 | 138 | 136 |
| 3 | 226 | 341 | 294 | 137 | 158 | 209 |
| 6 | 268 | 441 | 425 | 211 | 216 | 295 |
| 15 | 280 | 816 | 852 | 277 | 451 | 607 |
| 20 | 288 | 1087 | 1110 | 281 | 649 | 778 |

Why: most Data2G modes peak about 3 dB above average; VARA's faster ones 8-9 dB.

Limits:
- Favors VARA: told its mode and rough place, lead-in not counted. Data2G had to find the burst and read its header.
- Favors Data2G: our VARA decoder may be weaker than the real one; no control data counted in the n10 modes.
- One-way only, no replies. Changing only DATAC3's packet contents moved one figure from 76 to 83%, so ignore small gaps.
- Peak columns are interpolated from the average-power runs by a scratch script, not by compare.py.

The user has not chosen a modulation.

refs: explore/compare.py:data2g_burst, data2g_decode · 2026-12-26.14155215 · 2026-12-25.80696753

<!-- dnote:entry 2026-12-26.55806689
timestamp: 2026-12-26T10:30:06-05:00
marker: finding
parent_commit: "df535aa"
headline: "on peak power per delivered bit, VARA slow PSK and Data2G QPSK lead; Codec2 is 3-4 dB behind"
-->
## 2026-12-26.55806689 · [finding] · on peak power per delivered bit, VARA slow PSK and Data2G QPSK lead; Codec2 is 3-4 dB behind · df535aa

Scored the measured 500 Hz modes on Rob's two goals together: peak power close to mean power, and least energy per delivered bit. Peak-to-average (dB) plus the least energy needed per delivered bit (dB) is the peak-power cost per bit. VARA's slow PSK and Data2G's 10-carrier QPSK lead; Codec2 is 3-4 dB behind.

| mode | full bit/s | peak dB | energy/bit dB | total dB |
|---|---|---|---|---|
| VARA 500/3 (8-FSK) | 57 | 0.0 | <=12.2 | <=12.2 |
| VARA 500/5 (PSK) | 171 | 1.5 | 10.9 | 12.4 |
| Data2G n10-qpsk-r1/3 | 173 | 2.9 | 10.3 | 13.2 |
| Data2G fsk8r50-r1/2 | 45 | 0.5 | <=13.1 | <=13.6 |
| Data2G n10-qpsk-r1/2 | 259 | 2.8 | 11.1 | 13.9 |
| Data2G n10-16qam-r1/3 | 342 | 2.9 | 11.6 | 14.5 |
| DATAC3 | 296 | 4.1 | 12.1 | 16.2 |
| DATAC4 | 80 | 3.9 | 12.5 | 16.4 |
| VARA 500/7 (OFDM) | 431 | 8.1 | 11.8 | 19.9 |
| Data2G n10-16qam-r3/4 | 796 | 3.9 | 17.2 | 21.1 |
| VARA 500/10 (OFDM) | 871 | 8.8 | 15.9 | 24.7 |

How: energy per delivered bit = SNR + 10 log10(3000 / (full rate x share delivered)), minimised over the tested SNRs (interpolated). It is usually lowest at 50-70% delivery. The tone modes still delivered over 80% at -6 dB, the weakest level tested, so their figures are upper limits. Data2G's fsk figure includes a control codeword that takes half the airtime. Gaps under about 1 dB mean nothing; the caveats of 14869604 apply. Computed by a temporary script, not in git, from the JSON that compare.py --out writes.

refs: explore/compare.py; entries 2026-12-26.14869604, 2026-12-26.14155215; ground rule SNR

<!-- dnote:entry 2026-12-26.55806995
timestamp: 2026-12-26T10:30:06-05:00
marker: finding
parent_commit: "df535aa"
headline: "calculated 500 Hz ceilings at -6 dB: MSK 291 bit/s, 8-FSK 143, four phases per cell 497, Shannon 561"
-->
## 2026-12-26.55806995 · [finding] · calculated 500 Hz ceilings at -6 dB: MSK 291 bit/s, 8-FSK 143, four phases per cell 497, Shannon 561 · df535aa

Calculated, not tested: in 500 Hz under fading, MSK read by phase (417 symbols/s, constant power) has a ceiling of 291 bit/s at -6 dB. Energy-detected 8-tone FSK has 143; the best mode measured delivered 70. But MSK is not near the limit either: four phases in every cell would reach 497.

bit/s in 500 Hz, fading, SNR as average power in 3 kHz:

| SNR dB | Shannon | 4 phases/cell | MSK | 8-FSK energy | measured, equal avg | measured, equal peak |
|---|---|---|---|---|---|---|
| -9 | 354 | 337 | 225 | 113 | - | - |
| -6 | 561 | 497 | 291 | 143 | 70 | ~45 |
| -3 | 835 | 659 | 342 | 163 | 136 | 85 |
| 0 | 1171 | 794 | 375 | 174 | 213 | 138 |
| 3 | 1559 | 884 | 395 | 181 | 341 | 209 |
| 6 | 1983 | 938 | 405 | 184 | 441 | 295 |

What this shows:
- FSK's shortfall is mostly sparse use of cells, not ignoring phase. Reading the same 8 tones by phase gives only 159 at -6 dB; halving their spacing as well gives 276.
- -6 dB in 3 kHz is +1.8 dB inside 500 Hz, so bandwidth already matters there. MSK in 2.5 kHz: 680 at -6 dB, 1357 at 0 dB.
- 4 phases/cell is a bound: filtered to 500 Hz it would not have constant power.

How: Monte Carlo mutual information; ideal code, receiver knows the channel, fading fully averaged. MSK counted as two-phase at 500/1.2 symbols/s. Ceilings are not directly comparable with a real receiver's results. Scripts were temporary, not in git.

refs: entry 2026-12-26.14869604; ground rule SNR

<!-- dnote:entry 2026-12-26.55807506
timestamp: 2026-12-26T10:30:07-05:00
parent_commit: "df535aa"
headline: "proposed own modem: constant-power MSK read by phase, one endless low-rate code, no speed levels"
-->
## 2026-12-26.55807506 · proposed own modem: constant-power MSK read by phase, one endless low-rate code, no speed levels · df535aa

Proposal by Claude, not a decision: a two-station link built from the physics, for Rob's goals of constant power and least energy per bit. Now the starting point to test, not a proven or optimal scheme.

- Signal: MSK, two tones 208 Hz apart, switching every 2.4 ms with continuous phase; 417 symbols/s in 500 Hz, 0 dB peak ("fractional FSK" at half spacing).
- Known bits: about 8%, scattered, for timing, tuning and a first channel estimate, refined from decoded data.
- Code: one low-rate code, any prefix usable, every data bit spread over the whole transmission, sent until the receiver says done. No packets, no speed levels.
- Receiver: two-or-three-tap echo model, soft values weighted by local noise, a few rounds of decode and re-estimate.

Why: fading near 1 Hz spans about 100 symbols, so the channel is cheap to learn; the code should average over fades, not survive them packet by packet; one endless code replaces mode selection.

Correction to what Rob was told: Claude called MSK near-optimal at weak signals, with denser signals needed only above about 6 dB, and said bandwidth is not scarce. Wrong: MSK reaches 52% of Shannon at -6 dB. A denser constant-power signal (four-level or smoother CPM) is worth evaluating from the start.

Rejected: energy-detected 8-FSK with 16 ms slots. It is a fast FT8, nearly what VARA 500/1-3 and Data2G fsk8r50 already send, and its ceiling is low.

Unproven: any real receiver. Assuming 3 dB of loss (a guess) plus 8% known bits, MSK would give about 205 bit/s at -6 dB. Real band noise, faster fading and long echoes would cost more. Natural test: build it into explore/compare.py on the same recordings.

refs: entries 2026-12-26.55806995, 2026-12-26.14869604; explore/compare.py; ground rule settled vs proposed

<!-- dnote:entry 2026-12-26.55808023
timestamp: 2026-12-26T10:30:08-05:00
parent_commit: "df535aa"
headline: "Rob's phase-function modulation: cross-talk can be undone, the starting guess is the hard part; not evaluated"
-->
## 2026-12-26.55808023 · Rob's phase-function modulation: cross-talk can be undone, the starting guess is the hard part; not evaluated · df535aa

Rob's idea: one interval T, constant power, phase phi(t) = sum of a_k phi_k(t) with orthogonal phi_k. Status: reasoned about, not evaluated. Claude's objections were unquantified and one was wrong (weak in-band signal does not prevent correlation over a long interval).

What the reasoning established:
- Budget: tones x symbols/s = B; orthogonal waveforms in B x T number at most B x T, and FSK and LoRa reach it. FSK rate = B log2(M)/M.
- Expanding exp(j phi): term n holds sigma^(2n) exp(-sigma^2)/n! of the power (sigma = rms phase swing, radians). Term 1 is the linear scheme and never exceeds 37%; higher terms are deterministic cross-talk.
- The cross-talk can be undone. Sensitivities j phi_k exp(j phi) are orthonormal at every point when the phi_k are, so no dual basis is needed: rotate the received signal back by the current guess, correlate the leftover with each phi_k, correct, repeat.
- It fails globally: the guess must be within about a quarter turn everywhere, and far-apart messages can give nearly equal waveforms (FM's threshold).
- Pieces that do not overlap in time have no cross-talk at all; that is FSK and CPM.
- Binary a_k: decisions are exact and can be peeled; start every a at 1/2; leftover is about half a step x sqrt(N), so more functions means smaller steps. Sparse a_k keeps the swing small.

Prior work found in three searches: constant-envelope OFDM with index modulation (IEEE TVT 2024, abstract only); sparse superposition codes (reach capacity, but linear, not constant power); combinatorial FSK (NASA 1991). Nothing found that is sparse, constant power, strongly coded and aimed at weak HF signals.

Open: achievable rate, and a receiver under echo and fading. Needs calculation or simulation.

refs: entries 2026-12-26.55806995, 2026-12-26.55807506

<!-- dnote:entry 2026-12-26.58562604
timestamp: 2026-12-26T11:16:02-05:00
marker: finding
parent_commit: "df535aa"
headline: "exact-cancellation phase families (N^2 symbols in N cells) spill out of band at constant power; gain under 10%"
-->
## 2026-12-26.58562604 · [finding] · exact-cancellation phase families (N^2 symbols in N cells) spill out of band at constant power; gain under 10% · df535aa

Phase built from powers of time gives exact cancellations, but the symbol family they produce does not fit a real band at constant power: charged for the width it occupies, it gains under 10% over plain tones.

On paper: N cells per symbol (N prime), sample phase 2*pi*(k*n + c*n^2)/N, so N tones x N sweep rates = N^2 symbols. Any two are orthogonal or correlated at exactly 1/sqrt(N) (checked: 0.378 for N=7, 0.277 for N=13). It is a Reed-Solomon code written into the phase. Energy-only ceilings at -6 dB, fading, N=13: tones 110 bit/s, tones x sweeps 200, with a cubic layer 267.

Why it fails: steep sweeps must wrap round the band edge, and each wrap spills. Constant-power streams held 99% of their power in 1.29-1.79 x the band (N=13, 3 to 13 sweep rates) against 1.01 for tones; the cubic layer needs about 1.6 x. Charged for that: N=13 tones 119, 7 sweep rates 131, all 13 120; N=7 143 -> 147. Filtering the spill away brings the peaks back.

Underlying reason: a constant-power signal in a band has one free quantity per cell, how its frequency moves. Cancellations move power around but add no second quantity.

Related exact shapes: ramp of one turn = pure tone; parabola = flat spectrum; square of a quarter turn each way = two-phase PSK; sinusoid of 2.405 rad removes the carrier. Two sinusoidal phase tones at 2.405 rad (touch-tone in the phase, 4 x 4 = 16 symbols) need 57 cells for 99% of power, far worse than 16-FSK; a starting phase theta only rotates line n by n*theta.

How: Monte Carlo mutual information, ideal outer code, fading constant per symbol.

refs: explore/ceilings/poly.py, explore/ceilings/spill2.py, explore/ceilings/dtmf.py; entry 2026-12-26.55808023

<!-- dnote:entry 2026-12-26.58563136
timestamp: 2026-12-26T11:16:03-05:00
marker: finding
parent_commit: "df535aa"
headline: "calculated: frequency paths between tones carry 1.6-2x FSK at constant power without channel phase"
-->
## 2026-12-26.58563136 · [finding] · calculated: frequency paths between tones carry 1.6-2x FSK at constant power without channel phase · df535aa

Calculated, not tested: symbols that are frequency paths between tones, never wrapping, stay in band at constant power and carry 1.6-2 times FSK when the receiver does not know the channel phase.

A symbol is a start tone and an end tone joined by a straight sweep, optionally bent through a middle tone: N^2 or N^3 choices per N cells. Neighbouring paths correlate up to 0.90-0.96 (median about 0.3), so the outer code must take soft evidence on every candidate; hard decisions per symbol would be poor. Receiver: undo each candidate sweep, then one small Fourier transform. Symbols last 10-14 ms in 500 Hz.

Ceilings, bit/s, fading, sized so 99% of power is in 500 Hz, at -6 / 0 / 3 dB:

| signal | phase needed | -6 | 0 | 3 |
|---|---|---|---|---|
| 7 tones (FSK) | no | 140 | 178 | 188 |
| 7 tones, straight paths (49) | no | 234 | 337 | 364 |
| 7 tones, curved paths (343) | no | 255 | 406 | 462 |
| 7 tones, curved paths | yes | 338 | 465 | 499 |
| MSK | yes | 295 | 379 | 399 |

Sized by the 26 dB rule every figure shrinks and the ranking against smoothed MSK changes; see the width entry logged with this one.

Why paths and not the exact-cancellation family: they need no wrap, so they do not spill.

Unproven: an echo makes a path look like its neighbour (not modelled); fading within a symbol; a real outer code; prior art not searched (nearest names: partial-response CPM, chirp-slope keying).

refs: explore/ceilings/lines.py, explore/ceilings/smooth.py; ground rule SNR

<!-- dnote:entry 2026-12-26.58563647
timestamp: 2026-12-26T11:16:03-05:00
marker: finding
parent_commit: "df535aa"
headline: "by the 26 dB width rule plain MSK is 3.2 symbol rates wide; no frequency jumps is what contains a signal"
-->
## 2026-12-26.58563647 · [finding] · by the 26 dB width rule plain MSK is 3.2 symbol rates wide; no frequency jumps is what contains a signal · df535aa

Sized by this project's 26 dB width rule, plain MSK is 3.16 symbol rates wide and its ceiling at -6 dB falls from 295 to 136 bit/s. The condition that contains a constant-power signal is no frequency jumps between symbols; smoother polynomial joins add nothing more.

Widths in nominal bands (99% of power / 99.75%, the total-power reading / density 26 dB below the in-band mean), then ceilings in bit/s at -6 and 0 dB when the density width is 500 Hz, without phase ; with phase:

| signal | widths | -6 dB | 0 dB |
|---|---|---|---|
| MSK | 1.19 / 2.03 / 3.16 | - ; 136 | - ; 152 |
| GMSK BT 0.3 | 0.91 / 1.03 / 1.25 | - ; 272 | - ; 359 |
| 7 tones, jumps | 1.03 / 1.31 / 1.91 | 89 ; 93 | 99 ; 103 |
| 7 tones, short quintic glides | 1.00 / 1.06 / 1.38 | 115 ; 127 | 136 ; 140 |
| curved paths, jumps | 1.09 / 1.34 / 1.81 | 194 ; 237 | 272 ; 298 |
| linked straight paths | 0.97 / 1.09 / 1.41 | 127 ; 174 | 216 ; 243 |
| same, quintic joins | 1.03 / 1.16 / 1.41 | 126 ; 163 | 214 ; 240 |
| same, flat at band edge | 1.00 / 1.12 / 1.34 | 140 ; 179 | 226 ; 255 |
| linked, with middle tone | 1.16 / 1.34 / 1.69 | 177 ; 230 | 293 ; 317 |

"Linked": a symbol starts on the tone where the last ended, a new tone every half symbol. "Flat at band edge": frequency = A sin(straight line), the Chebyshev-style substitution; worth 5-10%, nothing once a middle tone is added. Cubic and quintic joins and flatter-ended middle shapes matched straight lines within noise, because they move faster mid-symbol. What limits containment is speed: a sweep at rate mu smears by about sqrt(mu).

Corrections: earlier ceilings used 99% of power. With phase known, GMSK matches or beats every path family tried; the paths' advantage is only without phase. The MSK in proposal 55807506 should be Gaussian-smoothed.

Assumed: GMSK loses 0.5 dB to MSK (from memory). The density reading is Claude's own implementation, about 8 Hz resolution. About 25 combinations tried, not a search.

refs: explore/ceilings/smooth.py; ground rule signal width; entry 2026-12-26.55807506

<!-- dnote:entry 2026-12-26.58564182
timestamp: 2026-12-26T11:16:04-05:00
parent_commit: "df535aa"
headline: "what to try next for our own modem: 13 items, ceiling tool first, then GMSK and linked-path candidates"
-->
## 2026-12-26.58564182 · what to try next for our own modem: 13 items, ceiling tool first, then GMSK and linked-path candidates · df535aa

What Claude thinks we should try for our own modem, in order. Rob asked for the list; none of it is decided.

To rank ideas before building:
1. A ceiling calculator that handles memory (information rate of a finite-state signal). Needed for Gaussian-smoothed paths and any linked scheme; today's ceilings are genie-aided per-interval bounds.
2. Check what the ranking rests on: GMSK's assumed 0.5 dB loss, the 26 dB density reading against the width test in handoff/six, and prior art for the path family.

Candidates, constant power, 500 Hz by the 26 dB rule:
3. Phase-known baseline: GMSK BT 0.3 (ceiling 272 bit/s at -6 dB), about 8% known bits, iterative channel estimate, two-or-three-tap echo model.
4. No-phase candidate: linked paths with a middle tone (7 tones, a new tone every half symbol; ceiling 177), and curved paths with jumps (194).
5. Gaussian smoothing applied to 4.
6. Sweep of tone count (2, 4, 5, 7, 8, 13), tone spacing including closer than one per symbol, and time between tones. Four tones was never calculated on its own terms.
7. A four-level Gaussian-smoothed signal for 0 dB and up, where two levels saturate near 400 bit/s.
8. Path shapes found by numerical optimisation against the 26 dB limit; prolate-spheroidal shapes.
9. Band-edge flattening on linked straight paths (5-10%).
10. Rob's overlapping phase-function idea with sparse or binary coefficients: a rate calculation, then the rotate-and-correlate receiver.
11. Above about 0 dB, give up constant power: filtered four-phase at equal peak power. Also 2.5 kHz in place of 500 Hz (MSK ceiling 680 against 292 at -6 dB, 99% reading).

Code and receiver:
12. One low-rate code sent until "done", each bit spread over the whole transmission; outer code fed soft evidence on all 49-343 candidates per symbol; evidence weighted by local noise.

Test, for whatever survives:
13. Build into explore/compare.py: same recordings and real noise, equal average and equal peak power, widths by both 26 dB readings, against VARA and Data2G. Then echo and fading from real, perhaps recorded, channels.

Low priority, both shown inefficient: sinusoidal phase tones at 2.405 rad; wrapped sweep families.

refs: entries 2026-12-26.58562604, 2026-12-26.58563136, 2026-12-26.58563647, 2026-12-26.55807506, 2026-12-26.55808023, 2026-12-26.55806995; explore/ceilings/; explore/compare.py

<!-- dnote:entry 2026-12-26.60523406
timestamp: 2026-12-26T11:48:43-05:00
marker: finding
parent_commit: "df535aa"
headline: "decoded VARA frames give real HF paths: 51 paths on 13 links, fading as assumed, echoes milder"
-->
## 2026-12-26.60523406 · [finding] · decoded VARA frames give real HF paths: 51 paths on 13 links, fading as assumed, echoes milder · df535aa

A decoded VARA frame can be turned into a measurement of its path: the checksum tells us exactly what was sent, so what arrived is fitted to delayed copies of it with smoothly changing strengths. Of 119 decoded 500 Hz frames, 51 on 13 links were strong enough (over 2 dB in 3 kHz) and are in explore/paths.npz.

Evidence it works:
- Known two-path channels: predicts a different signal to -17 to -29 dB of its power at up to 1 Hz fading, -11 to -25 dB at 3 Hz (paths.py check).
- Real frames: for typical frames the unexplained part equals the noise beside the signal. PSK frames leave 3-8 dB more, so our copy of those is less exact.

Real paths, median (10-90%): fading 0.8 Hz (0.3-1.2), swing within a frame 9 dB (4-17), delay spread 0.55 ms (0.26-1.2), unevenness across 460 Hz 4 dB (1.7-7.9). The simulated 2 ms / 1 Hz path measured the same way: 0.8 Hz, 10 dB, 1.1 ms, 12 dB. Fading as assumed, echoes milder.

Limits: 500 Hz only (2300 Hz frames were too weak); about 5 s each; echoes under 1 ms apart not separated; fitting error matters above about 20 dB SNR. One afternoon, 20/40/80 m, half the frames from the two ends of one 20 m contact.

Gotchas: vara.cut scales its output by fs/3000 (24 dB at 48 kHz), so never compare its power with raw samples. VARA whitens filler bits too (500/3: 12 of 12 frames); vara.modulate now does the same, decoding is unaffected. Searching for failed copies of known frames was inconclusive.

refs: explore/paths.py, explore/paths.npz, explore/vara.py:modulate; ground rule SNR

<!-- dnote:entry 2026-12-26.60523956
timestamp: 2026-12-26T11:48:43-05:00
marker: finding
parent_commit: "df535aa"
headline: "modes decode somewhat better on measured paths than on simulated ones, and rank about the same"
-->
## 2026-12-26.60523956 · [finding] · modes decode somewhat better on measured paths than on simulated ones, and rank about the same · df535aa

Through measured paths, modes decode somewhat better than through our simulated 2 ms / 1 Hz path, and rank about the same. So earlier comparisons stand, on the harsh side.

Percent decoded, equal average power, 54 frames per cell, nine T20:07 recordings, each frame evened to the same power:

| mode, SNR | no fading | measured, run 1 | measured, run 2 | simulated |
|---|---|---|---|---|
| 500/5, -6 dB | 57 | 52 | 39 | 28 |
| n10-qpsk-r1/3, -6 | 78 | 69 | 61 | 39 |
| n10-qpsk-r1/2, -3 | 84 | 71 | 63 | 50 |
| DATAC3, -3 | 59 | 50 | 35 | 19 |
| 500/7, 0 | 76 | 72 | 63 | 54 |
| n10-16qam-r1/2, 3 | 82 | 65 | 59 | 52 |

The two runs differ only in which paths and packet contents were drawn: up to 15 points, moving all modes together. So with 13 links, compare modes only within one run, where they share paths, and do not quote absolute rates to better than about 1 dB. Claude first told Rob "about 1 dB easier" from run 1 alone; run 2 says less.

Run 1 was a throwaway script; run 2 is compare.py --path measured. The default --path simulated still reproduces the earlier DATAC3 and DATAC4 results exactly.

refs: explore/compare.py, explore/paths.py:replay; entries 2026-12-26.14155215, 2026-12-26.14869604

<!-- dnote:entry 2026-12-26.60524496
timestamp: 2026-12-26T11:48:44-05:00
marker: decision
parent_commit: "df535aa"
headline: "queued modem experiments are to be judged on one realistic test-bed: real noise plus measured and simulated paths"
-->
## 2026-12-26.60524496 · [decision] · queued modem experiments are to be judged on one realistic test-bed: real noise plus measured and simulated paths · df535aa

Rob wants a realistic test-bed over which every queued modem experiment is evaluated. Its first version exists: compare.py puts a signal through a chosen path, adds it to real band recordings with real noise, and scores decoding.

How to use it (Claude's rules, from what the measurements showed):
- Run each design on --path measured for realism and --path simulated (or simulated-even) for stress; trust a winner only if it leads on both.
- Compare within one run, so modes share paths, places and noise. Report equal average and equal peak power.
- Stay within 500 Hz and about 20 dB SNR. Paths are about 5 s; longer signals replay them back and forth.
- Each frame is evened to the same power, so slow fades between frames are not included yet.

Why both paths: the library holds only paths good enough to decode a frame. Probably modest, since slow tone probes are tough and we set SNR ourselves; the larger biases are that people choose working links, extreme paths are missing, and there are few links.

To make it more realistic, best first:
1. Measure the bias: send probe levels through ever worse simulated paths, find where they stop decoding, weight the library by it.
2. HF beacons on 14.100 and 18.110 MHz: fixed public schedule, both inside our recordings, so absences count too. Mostly carriers: good for fading, poor for echoes.
3. VARA control frames (about 400): identified by tone pattern, not checksum.
4. More recordings: other times of day, dawn and dusk, more bands and receivers.
5. A slot for our own modems in compare.py, whose list of modes is now VARA, DATAC and Data2G only.
6. Slow fades between frames, and wider probes for 2.5 kHz.

Recordings (29) and decoded-frame lists are now in explore/recordings/, ignored by git: they hold other people's messages.

refs: explore/compare.py, explore/paths.py; entries 2026-12-26.60523406, 2026-12-26.60523956, 2026-12-26.58564182

<!-- dnote:entry 2026-12-26.63767464
timestamp: 2026-12-26T12:42:47-05:00
marker: finding
parent_commit: "df535aa"
headline: "path library grown to 111 paths on 23 links; using only decoded frames hides little"
supersedes: ["2026-12-26.60523406"]
-->
## 2026-12-26.63767464 · [finding] · path library grown to 111 paths on 23 links; using only decoded frames hides little · df535aa

The path library now holds 111 paths on 23 links (was 51 on 13), and building it only from decoded frames hides little. Added: 20 minutes on nine receivers from 16:54 UTC on 2026-12-26. 398 frames decoded, 225 above 2 dB, at most 40 kept per link; one 40 m contact gave 154.

Why the bias is small:
- Each of the first 51 paths, sent new frames of its own level at its measured strength in white noise: 100% decode.
- 500/1 to 500/3 at +2 dB decode through every simulated path tried, up to 30 Hz fading and 8 ms echoes; 500/4 loses only the 30 Hz ones, 500/5 also most 8 ms echoes.
- Of 173 rejected frames only 9 stood out strongly beside their channel; the rest were simply weak.
So no path weighting was added. Not covered: this decoder was told where the frame was, so losses in the blind search are untested, and links nobody tried to use are still absent (see the time-station entry).

Median path (10-90%): fading 0.6 Hz (0.35-1.1), swing 10 dB (5-18), delay spread 0.9 ms (0.3-1.7), unevenness 6 dB (1.7-14). The new 40 m link is rougher across frequency than the 20 m ones.

Gotcha: our VARA receiver often reports PSK frames exactly one symbol rate (93.75 Hz) off frequency. The bits still decode, but a waveform rebuilt there does not fit. paths.py now tries the neighbouring tunings, which rescued 20 frames; the frequencies in the hit lists are still wrong by that much. A link now also means one two-hour session.

refs: explore/paths.py:measure_one, explore/paths.py:bias, explore/survey.sh (paths)

<!-- dnote:entry 2026-12-26.63767809
timestamp: 2026-12-26T12:42:47-05:00
marker: finding
parent_commit: "df535aa"
headline: "WWV time-station check: the path library is realistic if slightly kind, the simulated path is harsh"
-->
## 2026-12-26.63767809 · [finding] · WWV time-station check: the path library is realistic if slightly kind, the simulated path is harsh · df535aa

The measured path library resembles what the always-on time station WWV shows; the simulated 2 ms / 1 Hz path is much harsher than either. WWV transmits whether or not anyone can decode it, so it checks the library independently of decoding.

Medians over 5 s pieces, all measured the same way:

| | WWV | library | simulated |
|---|---|---|---|
| fading, Hz | 0.39 | 0.47 | 0.99 |
| swing at one frequency, dB | 11 | 8 | 16 |
| likeness 200 Hz apart (1 = same) | 0.96 | 0.98 | 0.40 |

The library is slightly kind. The simulated path is not unreal, though: the one ocean link (EA8, 15 MHz) faded at 1.4 Hz with 16 dB swing, no gentler than it. Hence the rule to lead on both.

Slow fading: mean power of 5 s pieces varied by 2.2 to 4.8 dB (standard deviation) over ten minutes, median 3.4. That sets the new measured-slow path.

Thin evidence: four usable links (K3GMQ 10 and 20 MHz, N3NYN 15, EA8DF4UE 15), one ten-minute session at 16:55 UTC on 2026-12-26; likeness from three of them. WWV 5 MHz at K1JFJ, 20 MHz at S55HH and CHU 14.67 at Wessex were too weak.

Dead ends: HF beacons on 14.100 and 18.110 MHz were too weak, two or three of 18 visible. Comparing tones 500 Hz apart misleads: a 2 ms echo repeats every 500 Hz and the library's delay grid every 600 Hz. Receivers refuse iq (12 kHz) mode; use iq48.

refs: explore/stations.py, explore/paths.py:SLOW; recordings in explore/recordings/timestations (git-ignored)

<!-- dnote:entry 2026-12-26.63768127
timestamp: 2026-12-26T12:42:48-05:00
marker: decision
parent_commit: "df535aa"
headline: "the modem test-bed is finished for 500 Hz signals, with a slot for our own modems and equal-peak-power scoring"
supersedes: ["2026-12-26.60524496"]
-->
## 2026-12-26.63768127 · [decision] · the modem test-bed is finished for 500 Hz signals, with a slot for our own modems and equal-peak-power scoring · df535aa

The test-bed Rob asked for is finished for 500 Hz signals. Our own modems now plug in through explore/modems.py and are scored beside VARA, Data2G and DATAC3. The earlier rules stand: a winner must lead on both measured and simulated paths, and modes are compared within one run.

What changed since the first version:
- A slot for our modems. Endless codes are charged only for the airtime they needed, and that claim is rechecked on shortened audio. A test modem that always answered and one that understated its airtime were both caught.
- Each run ranks modes at equal average and equal peak power, with ranges over recordings, and shows widths by 99% power and by the 26 dB rule.
- measured-slow adds drift in strength between frames.
- compare.py now defaults to measured,simulated-even. Use --path simulated --average-only to reproduce older tables; DATAC3 and DATAC4 came out identical.
- Known answers (compare.py --check): uncoded tone errors match theory (0.337 against 0.337 at -12 dB), and DATAC3 through our slot scores within one frame of 80 of the built-in one.

Dropped from the old list: weighting the library (bias is small), HF beacons (too weak, WWV used instead), VARA control frames (not needed once the bias proved small).

Still missing: dawn, dusk and night; paths wider than 500 Hz; more receivers. To add a session: survey.sh record DIR 2, then survey.sh paths DIR, with DIR under explore/recordings. It measures decoding, not finding. Recordings are 5.9 GB and exist only on Rob's machine.

refs: explore/compare.py, explore/modems.py, explore/paths.py, explore/stations.py, explore/survey.sh; try-list 2026-12-26.58564182

<!-- dnote:entry 2026-12-26.63768452
timestamp: 2026-12-26T12:42:48-05:00
marker: finding
parent_commit: "df535aa"
headline: "scores to beat at equal peak power: Data2G leads from 0 dB up, level with VARA at -3 dB"
-->
## 2026-12-26.63768452 · [finding] · scores to beat at equal peak power: Data2G leads from 0 dB up, level with VARA at -3 dB · df535aa

The scores our own modem has to beat: at equal peak power Data2G leads from 0 dB up, and at -3 dB it is level with VARA. Useful bit/s of each family's best mode, measured / simulated-even paths, peak power in 3 kHz:

| peak SNR | VARA | Data2G | DATAC3 |
|---|---|---|---|
| -6 dB | 49 / 46 | 58 / 36 | 0 / 0 |
| -3 dB | 102 / 98 | 110 / 88 | 5 / 27 |
| 0 dB | 133 / 140 | 174 / 143 | 66 / 44 |
| 3 dB | 152 / 149 | 220 / 210 | 213 / 186 |
| 6 dB | 159 / 152 | 328 / 265 | 241 / 252 |
| 10 dB | 338 / 321 | 453 / 448 | 263 / 263 |

At 0 dB on simulated paths Data2G's lead over VARA is within the error range (131-167 against 127-152).

At equal average power VARA's OFDM levels 7 and 8 lead from 0 dB (313 against 215 at 0 dB, 420 against 328 at 3 dB, measured); their 9 dB peaks cost them that lead when peak power is what counts.

With slow fading added, scores fall by roughly 5-25% and the ranking holds.

Run of 2026-12-26: 54 frames per cell, 18 recordings (the T20:07 set and noon T17:04), ten modes: 500/2, /4, /5, /7, /8, DATAC3, n10 qpsk 1/5, 1/3, 1/2 and 16qam 1/2. VARA is read by our own receiver, which may be weaker than the real one. No clipping: real transmitters clip a little, which would help the OFDM levels.

refs: explore/compare.py:score; entries 2026-12-26.60523956, 2026-12-26.55806689

<!-- dnote:entry 2026-12-26.63782325
timestamp: 2026-12-26T12:43:02-05:00
marker: finding
parent_commit: "df535aa"
headline: "scores to beat at equal peak power: Data2G leads from 0 dB up, level with VARA below; slow fading costs both 4-23%"
supersedes: ["2026-12-26.63768452"]
-->
## 2026-12-26.63782325 · [finding] · scores to beat at equal peak power: Data2G leads from 0 dB up, level with VARA below; slow fading costs both 4-23% · df535aa

At equal peak power Data2G leads from 0 dB up, and at -3 dB and below it is level with VARA. The table in the entry this supersedes is right; its sentence on slow fading was not ("scores fall by roughly 5-25% and the ranking holds").

What slow fading (measured-slow) really does, useful bit/s at equal peak power, without / with it:

| peak SNR | VARA | Data2G | DATAC3 |
|---|---|---|---|
| -6 dB | 49 / 46 | 58 / 45 | 0 / 0 |
| -3 dB | 102 / 98 | 110 / 89 | 5 / 33 |
| 0 dB | 133 / 117 | 174 / 141 | 66 / 82 |
| 3 dB | 152 / 140 | 220 / 186 | 213 / 164 |
| 6 dB | 159 / 149 | 328 / 260 | 241 / 219 |
| 10 dB | 338 / 281 | 453 / 395 | 263 / 246 |

VARA and Data2G lose 4-23%. DATAC3 gains where it was barely working, because strong moments now get frames through. Data2G's small edge at -3 and -6 dB disappears; its lead from 0 dB up stays.

Same run as before: 54 frames per cell, 18 recordings, 2026-12-26.

refs: explore/compare.py:score, explore/paths.py:slow; entry 2026-12-26.63768452

<!-- dnote:entry 2026-12-26.65334788
timestamp: 2026-12-26T13:08:54-05:00
marker: finding
parent_commit: "54f101d"
headline: "our GMSK modem with an endless code beats VARA and Data2G at equal peak power up to 3 dB: 165 against 61 bit/s at -6 dB"
-->
## 2026-12-26.65334788 · [finding] · our GMSK modem with an endless code beats VARA and Data2G at equal peak power up to 3 dB: 165 against 61 bit/s at -6 dB · 54f101d

Our first own modem works and beats VARA, Data2G and DATAC3 at weak signals: constant-power GMSK (BT 0.3, 400 symbols/s, 500 Hz by the 26 dB rule, 0 dB peak) with one endless code. So the receiver can follow phase on real HF paths at -6 dB, which was the question that decided the queue's order.

Useful bit/s at equal peak power, measured / simulated-even paths, best mode of each family. 54 frames per cell, 18 recordings, GMSK not tuned on them:

| peak SNR | GMSK, 128 bytes | Data2G | VARA | Data2G if it always guessed the best speed |
|---|---|---|---|---|
| -6 dB | 165 / 161 | 61 / 49 | 60 / 47 | 88 / 64 |
| -3 | 205 / 204 | 118 / 96 | 102 / 105 | 159 / 130 |
| 0 | 229 / 230 | 182 / 148 | 130 / 146 | 219 / 206 |
| 3 | 255 / 255 | 210 / 210 | 152 / 155 | 300 / 252 |
| 6 | 286 / 291 | 308 / 289 | 159 / 162 | 379 / 372 |
| 10 | 308 / 321 | 429 / 463 | 305 / 321 | 448 / 478 |

Two levels cap it near 333 bit/s, so it loses above about 6 dB (above 0 dB against perfect speed choice).

Not only the endless code: one fixed frame, same 80 bytes in the same 3.7 s, decodes 88% at -6 dB average, Data2G r1/3 65% (about 25% at equal peak).

Against theory at -6 dB: white noise, steady 288 of 330 bit/s; white noise, measured paths 227 of 259 (long-run fading limit). On the band the loss is mostly 3 of 54 frames sitting under another signal 14-26 dB above the noise, a quarter of all airtime. No wrong answers, and none in 120 noise-only or foreign-GMSK trials.

Not tested: finding the signal blind, the cost of saying "done", transmitters. 128-byte messages take 3-6 s, longer than some rival frames.

refs: explore/gmsk.py, explore/modems.py:MODEMS; try-list 2026-12-26.58564182 items 3 and 12; entry 2026-12-26.63782325

<!-- dnote:entry 2026-12-26.65552045
timestamp: 2026-12-26T13:12:32-05:00
marker: finding
parent_commit: "54f101d"
headline: "calculated with memory: 4-12 gliding tones beat GMSK at every strength (550 against 361 bit/s at 0 dB) at constant power; shape barely matters"
-->
## 2026-12-26.65552045 · [finding] · calculated with memory: 4-12 gliding tones beat GMSK at every strength (550 against 361 bit/s at 0 dB) at constant power; shape barely matters · 54f101d

Four or more gliding tones beat two at every strength, at constant power: calculated ceilings rise 20-25% at -6 dB and 50-75% at 3-6 dB over GMSK. Paths between tones and multi-level smoothed FSK are the same thing: a linked straight path is a multi-level signal with a triangular pulse. So try-list items 4 to 9 are one family (tones, spacing, pulse), and one calculator with memory ranks them.

Ceilings, bit/s, fading, phase known, 500 Hz by the 26 dB rule, equal peak power:

| signal (tones, spacing in symbol rates, pulse) | -6 dB | 0 | 6 | 10 |
|---|---|---|---|---|
| 2, 1/2, Gaussian 0.3 (GMSK) | 282 | 361 | 391 | 399 |
| 4, 1/4, Gaussian 0.25 | 353 | 532 | 634 | 666 |
| 4, 1/6, Gaussian 0.25 | 334 | 543 | 719 | 787 |
| 8, 1/8, half-sine over 2 symbols | 344 | 550 | 709 | 768 |
| 8, 1/10, triangular (linked paths) | 337 | 551 | 746 | 829 |
| 12, 1/16, triangular | 334 | 555 | 797 | 939 |
| offset 4-phase, 35% roll-off, clipped to 2.0 dB peak | 340 | 566 | 688 | 721 |
| 16-level, 20% roll-off, clipped to 5.0 dB peak | 244 | 581 | 1051 | 1332 |

- Pulse shape and tone count hardly matter: about 40 of 130 combinations lie within 5% of the best at 0 dB. No case left for optimising path shapes (item 8) or band-edge flattening (item 9).
- Two levels with very heavy smoothing (raised cosine over 7 symbols) reach 335 / 487 / 572, still behind.
- Smaller spacing helps strong signals and costs a little when weak.
- Constant power gives up nothing at weak signals. Giving it up pays from about 6 dB (16-level).

How: information rate of a finite-state signal; plain MSK matches the exact answer within 0.006 bit. About 1% simulation noise. Clipped rows ignore clipping distortion. Equally likely symbols, receiver knows the path.

refs: explore/ceilings/memory.py; entries 2026-12-26.58564182, 2026-12-26.58563647, 2026-12-26.58563136

<!-- dnote:entry 2026-12-26.66668797
timestamp: 2026-12-26T13:31:08-05:00
marker: finding
parent_commit: "54f101d"
headline: "our 8-tone gliding modem leads VARA, Data2G and DATAC3 at every SNR from -6 to 10 dB at equal peak power, 187 to 513 bit/s"
-->
## 2026-12-26.66668797 · [finding] · our 8-tone gliding modem leads VARA, Data2G and DATAC3 at every SNR from -6 to 10 dB at equal peak power, 187 to 513 bit/s · 54f101d

Our second modem leads at every strength tested: 8 gliding tones, constant power, 484 Hz wide by the 26 dB rule, one endless code. At equal peak power it beats VARA, Data2G and DATAC3 from -6 to 10 dB; at equal average power it matches or beats them.

Useful bit/s, 128-byte messages, measured / simulated-even paths, 54 frames per cell, 18 recordings not used for tuning:

| SNR | 8 tones | GMSK | Data2G, equal peak | VARA, equal peak | best rival, equal average |
|---|---|---|---|---|---|
| -6 dB | 187 / 173 | 184 / 183 | 61 / 49 | 60 / 47 | 113 / 94 |
| -3 | 240 / 240 | 219 / 221 | 118 / 96 | 102 / 105 | 179 / 143 |
| 0 | 294 / 303 | 241 / 245 | 182 / 148 | 130 / 146 | 289 / 281 |
| 3 | 363 / 359 | 272 / 267 | 210 / 210 | 152 / 155 | 366 / 370 |
| 6 | 442 / 467 | 291 / 292 | 308 / 289 | 159 / 162 | 442 / 443 |
| 10 | 513 / 551 | 317 / 322 | 429 / 463 | 305 / 321 | 485 / 495 |

It also beats Data2G given perfect speed choice (88 at -6 dB, 448 at 10). No wrong answers. With 32-byte messages: 147, 269, 405 at -6, 0, 10 dB.

Design: 267 symbols/s; a symbol names one of 8 phases, and the tone is whatever carries the phase there; known symbols 5 in 40. What mattered in the receiver, by measuring what each stage lost: not counting unknown symbols as noise in the first path fit, centring on the middle of the echoes, and refitting from half-trusted guesses (full trust runs away). These took simulated-path information at 10 dB from 312 to 586 bit/s.

Prior art (web, 2026-12-26): known pieces: CPM with a phase-naming precoder, and turbo-decoded CPM. No HF or ham modem found combining them with an endless code; a quick search, not proof.

Limits: place given to 5 Hz and 5 ms, VARA read by our own receiver, "done" costs nothing here, one Mac core decodes faster than real time in Python.

refs: explore/cpm.py, explore/modems.py:MODEMS; entries 2026-12-26.65334788, 2026-12-26.65552045

<!-- dnote:entry 2026-12-26.66669134
timestamp: 2026-12-26T13:31:09-05:00
marker: finding
parent_commit: "54f101d"
headline: "Rob's phase-function modulation: sines are poor (281 bit/s at 0 dB), overlapping smooth steps are the 8-tone modem (550)"
-->
## 2026-12-26.66669134 · [finding] · Rob's phase-function modulation: sines are poor (281 bit/s at 0 dB), overlapping smooth steps are the 8-tone modem (550) · 54f101d

Rob's overlapping phase functions (try-list item 10): with sine functions they are poor, but with smooth steps as the functions they are the 8-tone modem that now leads. So the idea is evaluated, and its good form is built.

Phase = sum of a_k f_k(t) over a block, receiver knowing the channel phase, 500 Hz by the 26 dB rule, fading, calculated:

| functions and allowed values | -6 dB | 0 | 10 |
|---|---|---|---|
| sines, 3 per block, 8 values each | 169 | 281 | 407 |
| sines, 5 per block, values -1, 0, 1 | 133 | 251 | 363 |
| sines, 6 per block, present or absent (0/1) | 68 | 121 | 162 |
| overlapping smooth steps, 8 tones (explore/cpm.py) | 344 | 550 | 768 |

- Present/absent is the worst choice: the average phase is a constant offset that carries power and no information.
- Sines lose because fast ones make the frequency swing hard, which widens the signal. Steps move the phase and leave it there, so each buys distance that lasts.
- The rotate-and-correlate receiver is what cpm.py:search does: undo each candidate history's phase, correlate, and keep all histories in play instead of one guess.

55 sine combinations tried (2 to 8 functions, five step sizes); 3000 trials each, so a few percent of noise.

refs: explore/cpm.py:search; entries 2026-12-26.55808023, 2026-12-26.65552045

<!-- dnote:entry 2026-12-26.67304580
timestamp: 2026-12-26T13:41:44-05:00
marker: decision
parent_commit: "54f101d"
headline: "drop separate no-phase signals: our phase-reading modems still lead at -15 dB, 38-40 bit/s against 11 for the best rival"
-->
## 2026-12-26.67304580 · [decision] · drop separate no-phase signals: our phase-reading modems still lead at -15 dB, 38-40 bit/s against 11 for the best rival · 54f101d

Our phase-reading modems keep working down to -15 dB, where they carry 2.5 to 4 times what the rivals' modes without phase do. That was the last place a no-phase signal might have been needed, so the no-phase candidates (try-list items 4 and 5) are dropped as separate designs; their good part, gliding between tones, is in the 8-tone modem.

Useful bit/s, equal peak power, measured paths, 54 frames per cell, 18 recordings, our messages 32 bytes with up to 20 s to arrive:

| SNR | 8 tones | GMSK | best VARA | best Data2G | best no-phase ceiling calculated |
|---|---|---|---|---|---|
| -15 dB | 38 (91% arrive) | 40 (89%) | 9 | 11 | 49 |
| -12 | 53 | 51 | 23 | 22 | 92 |
| -9 | 83 | 85 | 41 | 24 (62 at equal average) | 145 |

The no-phase ceilings (7 tones, curved paths) are above what we achieve at -12 and -9 dB, but a ceiling assumes a perfect code and receiver, and the phase-reading ceiling is higher still at -6 dB and up. So this is a judgement on likely payoff, not a proof.

Choosing not to build them also avoids a second receiver.

refs: explore/cpm.py; explore/ceilings/smooth.py; entries 2026-12-26.66668797, 2026-12-26.58563136

<!-- dnote:entry 2026-12-26.68397477
timestamp: 2026-12-26T13:59:57-05:00
marker: finding
parent_commit: "54f101d"
headline: "8-tone modem with a notch for narrow interference: 208 bit/s at -6 dB to 526 at 10 dB, narrowest by every width reading"
supersedes: ["2026-12-26.66668797"]
-->
## 2026-12-26.68397477 · [finding] · 8-tone modem with a notch for narrow interference: 208 bit/s at -6 dB to 526 at 10 dB, narrowest by every width reading · 54f101d

The 8-tone modem now removes other people's narrow signals inside its channel, which raises it to 208 bit/s at -6 dB and 526 at 10 dB (from 187 and 513). These are its current scores; the table of rivals in the entry this supersedes stands.

Useful bit/s, constant power, measured / simulated-even paths, 54 frames per cell, 18 recordings:

| SNR | 128 bytes | 32 bytes |
|---|---|---|
| -6 dB | 208 / 194 | 174 / 147 |
| -3 | 260 / 256 | 246 / 192 |
| 0 | 307 / 317 | 297 / 307 |
| 3 | 381 / 388 | 347 / 365 |
| 6 | 462 / 489 | 383 / 407 |
| 10 | 526 / 561 | 416 / 434 |

How: narrow spots far louder than their surroundings are cut before the first try, then only what our own decoded signal does not explain is cut. Chosen on 108 frames of other recordings: 95% to 100% arrive, about 12% faster. The rivals' receivers were not given a notch, so part of this gain is receiver, not modulation; without it 8 tones still led.

Width in Hz, all readings (99% of power / total outside 26 dB down / density 26 dB below the inside's mean / below the highest point): 8 tones 312 / 375 / 484 / 422; GMSK 359 / 422 / 500 / 469; Data2G n10 531 / 562 / 641 / 625; VARA 500/5 531 / 578 / 641 / 625. Ours is narrowest on every one.

Checks on the final code: 0 false answers in 105 trials (noise, foreign 8-tone signals, right known symbols with a garbage message); compare.py --check passes. Speed, one core of the Mac, Python: 2.4 s of work for a 3.4 s message at -6 dB; worst case, pure noise for 16 s, 16.5 s, just over real time.

Still lost: 2 of 54 frames at -6 dB, under wide signals 20 dB or more above the noise.

refs: explore/cpm.py:loud, explore/cpm.py:Cpm; ground rule signal width; entry 2026-12-26.66668797

<!-- dnote:entry 2026-12-26.68397819
timestamp: 2026-12-26T13:59:57-05:00
marker: finding
parent_commit: "54f101d"
headline: "Data2G tidy-up retested: clean setup, injected bursts, K7EK's real calls and DATAC results all as logged"
-->
## 2026-12-26.68397819 · [finding] · Data2G tidy-up retested: clean setup, injected bursts, K7EK's real calls and DATAC results all as logged · 54f101d

The Data2G tidy-up works as committed; the retests noted on 2026-12-25 are done and nothing needed changing.

- setup.sh from scratch, in an empty copy: all six builds and burst files made, under 2 minutes.
- data2g.py --inject 6 --seconds 100: 23, 26 and 25 of 31 bursts decoded (K3FEF 40 m, N3NYN 30 m, K1JFJ 20 m, all 2026-12-25 20:07 UTC); 25 to 27 was logged before. The low one is the busy 40 m recording; I do not know which recordings the earlier figures came from.
- data2g.py on N3NYN 30 m, 20:17 UTC: K7EK's calls to WC9P found again, same session number, -10.7 to -12.6 dB. Took 107 s.
- datac.py --inject 0,3,6,10 --each 25 on K3GMQ 40 m: 171 of 200 decoded, 192 found, every cell the same as entry 2026-12-25.74536018.

refs: explore/setup.sh, explore/data2g.py, explore/datac.py:inject; entry 2026-12-25.80696468

<!-- dnote:entry 2026-12-26.68398135
timestamp: 2026-12-26T13:59:58-05:00
marker: finding
parent_commit: "54f101d"
headline: "calculated: width is the biggest lever left for our modem, 2.8x at 0 dB from 500 to 2500 Hz; shape and varying power matter less"
-->
## 2026-12-26.68398135 · [finding] · calculated: width is the biggest lever left for our modem, 2.8x at 0 dB from 500 to 2500 Hz; shape and varying power matter less · 54f101d

Where more speed could come from, calculated only, nothing built. Ceilings in bit/s, fading, phase known, equal peak power:

| option | -6 dB | 0 | 10 |
|---|---|---|---|
| 8 tones as built, 500 Hz | 344 | 550 | 768 |
| 8 tones, smoother pulse (raised cosine over 3 symbols), 500 Hz | 355 | 572 | 851 |
| 12 tones, 1/16 spacing, 500 Hz | 334 | 555 | 939 |
| 16-level, 20% roll-off, clipped to 5.0 dB peak, 500 Hz | 244 | 581 | 1332 |
| 8 tones, 1000 Hz | 492 | 895 | 1455 |
| 8 tones, 2500 Hz | 696 | 1554 | 3200 |

- Width is the big lever, even at weak signals: five times the width is worth 2 times at -6 dB, 2.8 at 0, 4 at 10. Total power is the same in every row.
- The smoother pulse needs a search about 8 times larger for 3-10%.
- Giving up constant power pays only for strong signals.
- What we get now is 56-68% of the ceiling. About 12% goes to known symbols; following fading between them and the code's own gap were the next largest losses in white noise.

At 2500 Hz an echo spans several symbols, so the receiver's search would need changing. Whether 500 Hz is a hard limit is Rob's call: automatic stations are held to it outside certain segments (47 CFR 97.221).

This covers the rest of try-list items 6, 7, 8 and 11.

refs: explore/ceilings/memory.py; entries 2026-12-26.65552045, 2026-12-26.58564182

<!-- dnote:entry 2026-12-26.72758915
timestamp: 2026-12-26T15:12:38-05:00
parent_commit: "54f101d"
headline: "where our own modem stands: try-list worked through, 8 tones leads, blind finding and on-air use untested"
-->
## 2026-12-26.72758915 · where our own modem stands: try-list worked through, 8 tones leads, blind finding and on-air use untested · 54f101d

The first pass through the try-list is over, and the 8-tone constant-power modem (explore/cpm.py) is the leading candidate for our own modulation. Rob has the step-by-step report but has not yet confirmed the choice of modulation.

What happened to each item of the try-list:

| items | outcome |
|---|---|
| 1, 2 | done: ceiling calculator with memory, all width readings, a quick prior-art search. GMSK's assumed 0.5 dB loss was never confirmed from sources; its ceiling is now calculated directly |
| 3, 12, 13 | built and scored on the test-bed |
| 6, 7 | tone counts and spacings calculated; only GMSK and the 8-tone and one 4-tone kind were built |
| 10, 11 | calculated only, apart from the smooth-step form of 10, which is the 8-tone modem |
| 4, 5, 8, 9 | not built: 4 and 5 by judgement (no-phase signals), 8 and 9 because shape barely matters |

GMSK's current scores are 184 bit/s at -6 dB to 317 at 10 dB (measured paths, equal peak). The 165 to 308 in its own entry came from an earlier version of the receiver.

Not shown by any test so far:
- finding the signal blind: the receiver is given the place to 5 Hz and 5 ms
- a real transmitter, night or dawn bands
- the cost of saying "done"
- VARA's own receiver: ours stands in for it

Waiting on Rob:
- whether to close the "simulate our own modem" thread
- whether 500 Hz is a hard limit. If not, a wider version is the biggest calculated gain; if so, Claude suggests blind finding next.

refs: explore/cpm.py, explore/gmsk.py, explore/ceilings/memory.py, explore/ceilings/phasefn.py; entries 2026-12-26.58564182, 2026-12-26.65334788, 2026-12-26.66668797, 2026-12-26.68397477, 2026-12-26.67304580, 2026-12-26.68398135

<!-- dnote:entry 2026-12-26.74980906
timestamp: 2026-12-26T15:49:40-05:00
marker: finding
parent_commit: "54f101d"
headline: "blind finding works: 214 of 216 added signals found, 209 decoded against 210 when told the place, down to -12 dB"
-->
## 2026-12-26.74980906 · [finding] · blind finding works: 214 of 216 added signals found, 209 decoded against 210 when told the place, down to -12 dB · 54f101d

Our 8-tone signal can be found with no knowledge of where or when, at almost no loss: over 18 recordings not used for tuning, 214 of 216 added signals found and 209 decoded, against 210 when the receiver is told the place. Finding is not the weak link: the four frames missed in tuning at -12 dB could not be decoded when told either.

128-byte messages, 36 frames per row, bit/s:

| SNR, path | found | decoded blind / told | bit/s blind / told |
|---|---|---|---|
| -12 dB, measured | 35 | 34 / 35 | 104 / 108 |
| -6, measured | 36 | 35 / 35 | 229 / 228 |
| 0, measured | 35 | 35 / 35 | 343 / 341 |
| 6, measured | 36 | 35 / 35 | 418 / 417 |
| -6, simulated-even | 36 | 35 / 35 | 224 / 224 |
| 0, simulated-even | 36 | 35 / 35 | 352 / 353 |

- Place comes out within about 1 Hz and 5 ms, about 1-2 s into the signal on average.
- False finds: 18 in 54 minutes of 48 kHz band, each costing a failed decode; no wrong answers, and 0 of 60 in the noise and foreign-signal trials.
- Cost: 0.12-0.13 s of one Mac core per second of 48 kHz band, search only.
- 32-byte messages: 71 of 72 decoded blind, but slower at -6 dB (133 and 204 bit/s in the two halves, against 198 and 215 told): some are over before the finder is sure.

What made it work: judging each fit against what is usual at that frequency (713 false finds in a minute became 1 in 6, together with a better pattern), and a second look that adds the runs in step for half a second.

Not tested: signals side by side (overlapping ones were 700 Hz or more apart), live streaming (whole recordings are searched after the fact), real transmitters. This settles the first item under "not shown" in 2026-12-26.72758915.

refs: explore/find.py:find, explore/find.py:confirm; entries 2026-12-26.72758915, 2026-12-26.68397477

<!-- dnote:entry 2026-12-26.74981246
timestamp: 2026-12-26T15:49:41-05:00
marker: decision
parent_commit: "54f101d"
headline: "all known runs in our 8-tone signal are now the same 5 symbols: search about 9x cheaper, no measurable speed cost; Costas tried, not chosen"
-->
## 2026-12-26.74981246 · [decision] · all known runs in our 8-tone signal are now the same 5 symbols: search about 9x cheaper, no measurable speed cost; Costas tried, not chosen · 54f101d

Every known run in our 8-tone signal is now the same 5 symbols (named phases 0 3 1 1 1), and the opening is that run four times. Before, every run was different. Rob said a slight cost in the waveform is fine if it makes the signal easier to detect, and suggested Costas arrays.

Why: one pattern to look for in place of dozens. The old signal is found about as well (16 of 18 at -12 dB, against 14) but its search took 1.55 s of one core per second of 48 kHz band, slower than real time, against 0.17 s.

Cost: no measurable speed. Same places, tuning recordings, 54 frames per cell, measured paths:

| known runs | -6 dB | 0 | 6 |
|---|---|---|---|
| all different (before) | 245 | 389 | 504 |
| 0 3 1 1 1 (chosen) | 248 | 391 | 513 |
| Costas, tones 0 7 5 6 1 | 244 | 392 | 511 |

Width by the strictest reading (density) rises from 484-496 to 500 Hz, so no margin is left; the other readings are 316-441 Hz. Power is still constant.

Costas rejected: found about the same (15 of 18 at -12 dB, against 14) but 15 false finds against 2 in 4.5 minutes of band. Our tones are 33 Hz apart, closer than a short block can separate, so all-different tones help less than in FT8. The chosen run came from trying all 4096 for least likeness to any steady tone; my first pick, 0 3 1 6 2, was 77% like one and drew hundreds of false finds.

The 128- and 32-byte messages now share the same known runs, so one search should find both (not tested together). The scores in 2026-12-26.68397477 are from the old runs; not rerun on the scoring recordings.

refs: explore/cpm.py:Cpm (alike), explore/find.py; entry 2026-12-26.68397477

<!-- dnote:entry 2026-12-26.75957873
timestamp: 2026-12-26T16:05:57-05:00
marker: finding
parent_commit: "f575e31"
headline: "two of our signals 500 Hz apart don't affect each other even at +20 dB; on the same frequency the stronger wins and equals block"
-->
## 2026-12-26.75957873 · [finding] · two of our signals 500 Hz apart don't affect each other even at +20 dB; on the same frequency the stronger wins and equals block · f575e31

Two of our own signals 500 Hz apart do not affect each other, even with the other 20 dB louder. On the same frequency the stronger one gets through and two equal ones mostly block each other.

Useful bit/s of the wanted signal (0 dB SNR, 128 bytes, gives up after 8 s; 399 alone), by how the other compares:

| apart | -10 dB | -5 | equal | +10 | +20 |
|---|---|---|---|---|---|
| 0 Hz | 324 | 205 | 33 | 0 | 0 |
| 125 | 347 | 279 | 137 | 0 | 0 |
| 250 | 384 | 371 | 330 | 118 | 0 |
| 375 | 398 | 395 | 398 | 359 | 176 |
| 500 | 393 | 394 | 394 | 390 | 393 |

- Same frequency and same start is worse (303, 115, 11 at -10, -5, equal), because the shared known runs line up.
- No wrong answers in any cell.
- So stations answering at once should sit 375-500 Hz apart and start at slightly different times.
- The finder is weaker than the decoder beside a louder neighbour: at 250 Hz and +10 dB it found 8% where 75% could be decoded when told. Probably partly because it drops weaker finds within 250 Hz of a better one.
- Not built: subtract the decoded louder signal, whose waveform is then known, and decode the one underneath.

Limits: 12 messages per cell, one neighbour, measured paths but simulated noise, nothing above +20 dB, no transmitter splatter.

refs: explore/crowd.py, explore/find.py:apart; entry 2026-12-26.74980906

<!-- dnote:entry 2026-12-26.75958218
timestamp: 2026-12-26T16:05:58-05:00
parent_commit: "f575e31"
headline: "a page of text (3,000 characters) takes about 2 min at -6 dB, 1 1/4 min at 0 dB, one station, uncompressed"
-->
## 2026-12-26.75958218 · a page of text (3,000 characters) takes about 2 min at -6 dB, 1 1/4 min at 0 dB, one station, uncompressed · f575e31

Rob's recurring question, "how long to send a page of text?": about 2 minutes on a weak signal (-6 dB) and 1 1/4 minutes on a fair one (0 dB), for one station, uncompressed. A page here is 3,000 characters, about 500 words.

| SNR | ours | best of VARA and Data2G |
|---|---|---|
| -15 dB | 10 1/2 min | 36 min |
| -12 | 4 min | 17 min |
| -6 | 2 min | 6 1/2 min |
| 0 | 1 1/4 min | 2 1/4 min |
| 6 | 50 s | 1 1/4 min |
| 10 | 45 s | 55 s |

Page size divided by the test-bed speeds: equal peak power, measured paths. Not one long transfer actually sent. The two lowest rows use 32-byte messages; -12 dB uses the 128-byte blind result for ours.

- Compressing to half (assumed, not built) halves these. Four equal stations answering in parallel would quarter them (arithmetic, not tested).
- Leaves out the request, "done" and gaps.
- What a signal at these strengths does to an S-meter, at 6 dB per unit, signal plus noise in 3 kHz: 10 dB is about 1 3/4 units above the noise, 0 dB half a unit, -6 dB under a quarter.

refs: ground rule SNR; entries 2026-12-26.68397477, 2026-12-26.67304580, 2026-12-26.74980906, 2026-12-26.63782325

<!-- dnote:entry 2026-12-26.75958549
timestamp: 2026-12-26T16:05:58-05:00
marker: finding
parent_commit: "f575e31"
headline: "why our modem leads: about half the -6 dB gain is constant power; energy per bit is similar to FT8's, so it is believable"
-->
## 2026-12-26.75958549 · [finding] · why our modem leads: about half the -6 dB gain is constant power; energy per bit is similar to FT8's, so it is believable · f575e31

The lead over VARA and Data2G is believable, and at weak signals about half of it is constant power. At -6 dB the best rival carries 61 bit/s at equal peak power and 113 at equal average power; ours carries 208. So constant power is worth about 1.8 times, and everything else (endless code, reading phase, a receiver that goes back over the signal) about 1.8 times more. These were not separated further.

Sanity check: at -6 dB ours spends about 5.6 dB of energy per bit over the noise density, on measured paths. FT8 at its -21 dB limit spends about 5.1 (77 bits, 12.6 s, limit quoted from memory). So nothing here is beyond known practice; the faster HF modes leave energy unused. Ours gets 56-68% of its own calculated ceiling.

Where the lead may shrink on the air:
- Strong signals: at 10 dB and equal average power it is only about 8%, and wide modes (2300 Hz VARA) should be much faster there.
- "Done" is free in the tests, while test messages last 2-5 s, so a one-second turnaround would hurt. Longer messages would fix much of it.
- Real transmitters tolerate some clipping, which helps the rivals.
- VARA is read by our own receiver, and the rivals had no notch (ours led without one).
- We built both the modem and the test.

The proof would be a side-by-side on-air test at the same peak power.

refs: ground rule SNR; entries 2026-12-26.68397477, 2026-12-26.66668797, 2026-12-26.68398135

<!-- dnote:entry 2026-12-26.75958877
timestamp: 2026-12-26T16:05:58-05:00
parent_commit: "f575e31"
headline: "side question: our approach could probably beat FT8 by 2-3 dB in 15 s, more by adding up repeats; arithmetic only"
-->
## 2026-12-26.75958877 · side question: our approach could probably beat FT8 by 2-3 dB in 15 s, more by adding up repeats; arithmetic only · f575e31

Side question from Rob, outside this project's direction: could the same approach beat FT8 at FT8's data rate? Probably by 2-3 dB in the same 15 seconds. Arithmetic only, nothing simulated; FT8 and FST4 figures are from memory.

- Room: FT8 decodes to about -21 dB (noise in 2.5 kHz, unlike our 3 kHz). The theoretical limit for 77 bits in that time is about -27 dB, so 6 dB is the most anyone could gain.
- Sources of gain: reading phase, 1-2 dB on a calm path; fewer known symbols (13% against FT8's 27%), about 0.8 dB.
- The larger win is an endless code that adds up repeats, about 3 dB per doubling of time: roughly -23 to -24 dB at 15 s, -26 to -27 at 30 s, -29 to -30 at a minute.

Cautions: at these strengths there may be too little signal to follow the phase before the path shifts, so the phase gain could vanish on disturbed paths. FST4 with one-minute transmissions already reaches about -28 dB, so the edge would be adapting automatically more than depth. FT8 reaches about -24 dB when it can guess part of the message; a fair comparison allows that to both.

refs: explore/cpm.py; entry 2026-12-26.67304580

<!-- dnote:entry 2026-12-26.77187419
timestamp: 2026-12-26T16:26:27-05:00
marker: finding
parent_commit: "e16623f"
headline: "a 1 s reply known in advance is heard 92% at -12 dB, 99% at -6, with no false stops in 6,000 pauses; plain-noise thresholds fail"
-->
## 2026-12-26.77187419 · [finding] · a 1 s reply known in advance is heard 92% at -12 dB, 99% at -6, with no false stops in 6,000 pauses; plain-noise thresholds fail · e16623f

A short reply whose whole waveform the listener knows in advance is heard reliably and is not confused with strangers' replies. One second is the right default length. Simulated only: measured paths, plain noise, nothing built into the modem.

Percent heard, 8 possible replies, starting anywhere in 0.9 s, up to 9 Hz off, bar set for one false stop in a million pauses:

| length | -15 dB | -12 | -9 | -6 |
|---|---|---|---|---|
| 0.5 s | 43 | 77 | 85 | 96 |
| 1 s | 79 | 92 | 98 | 99 |
| 2 s | 93 | 100 | 100 | 100 |

- False stops, 0.5 s reply: none in 6000 pauses holding only a stranger's reply at 0-20 dB; the best chance match scored 9e-4 against a bar of 1e-6. One in a million is extrapolated, not measured.
- Gotcha: the usual plain-noise threshold fails badly, since our signals are not plain noise to each other (strangers passed 95% at odds of 1e-3). Each fit must be judged against how well the wrong replies fit around the same moment. Averaging over the whole window, or per instant, was not enough.
- With an earlier, narrower detector (160 ms window), a stranger's reply on top, same frequency and time, at -6 dB: 86% heard if equal, 51% at +6 dB, 13% at +10.
- Not tested in the wide window: ordinary messages, real band noise.

refs: explore/reply.py:stat; entry 2026-12-26.75957873

<!-- dnote:entry 2026-12-26.77187759
timestamp: 2026-12-26T16:26:27-05:00
marker: finding
parent_commit: "e16623f"
headline: "pausing to hear 'done' costs about 10% on a 2,000-byte message but doubles a 128-byte one; computer audio is the slow part"
-->
## 2026-12-26.77187759 · [finding] · pausing to hear 'done' costs about 10% on a 2,000-byte message but doubles a 128-byte one; computer audio is the slow part · e16623f

Pausing to listen for "done" costs about 10% on a 2,000-byte message but doubles a 128-byte one. Real switching times make pauses 1.5 s on a well-connected radio and about 2.5 s on a slow one (my estimates), not the 0.9 s first assumed. All our earlier speeds leave this out.

Total time against sending non-stop, averaged over -12 to 6 dB:

| message | 0.9 s pause | 1.5 s | 2.5 s |
|---|---|---|---|
| 128 bytes | 1.66 | 1.91 | 2.33 |
| 512 | 1.21 | 1.29 | 1.40 |
| 2,000 | 1.07 | 1.09 | 1.12 |

Assumes the signal's strength is known from the last exchange, the receiver says how much more it needs to about 25%, and decoding finishes 0.3 s after the last sound. Our Python decoder does not manage that yet.

Switching times, from a web search:
- IC-7300, transmit to receive: about 15 ms (ARRL figures, garbled copy, confirm before relying on it).
- PACTOR asks for under 30 ms each way.
- ARDOP copes with sound-operated switching up to 300 ms.
- Software radios through virtual audio cables: about 470 ms or more (a VARA guide on Scribd).

So the computer's audio is the slow part, not the radio.

refs: explore/pauses.py; https://winlink.org/node/2308; entry 2026-12-26.74980906

<!-- dnote:entry 2026-12-26.77188098
timestamp: 2026-12-26T16:26:28-05:00
parent_commit: "e16623f"
headline: "proposed stop signal: a pattern computed from the message itself; network replies on a separate clear frequency with no pauses"
-->
## 2026-12-26.77188098 · proposed stop signal: a pattern computed from the message itself; network replies on a separate clear frequency with no pauses · e16623f

Proposed way to stop an endless signal, not yet built or confirmed by Rob in detail. Rob asked for few false stops, stops that can't be confused with other people's on a crowded band, and allowance for real transmit/receive switching.

The reply: "done" is a pattern computed from the decoded message itself, so only someone who has it can send it and the sender knows exactly what to look for. "Need this much more" is computed from a contact number carried in every block. Silence means nothing decoded yet. About 1 s long.

Network version (Claude suggests building this first; Rob has not chosen):
- The operator replies on a separate clear frequency. An idle station, linked by internet, hears it and tells the others to stop. Nobody pauses.

Two-station version:
- The sender pauses when the message should be finished, judging by the last exchange, and accepts a reply starting anywhere in 0.9 s; the window narrows as stations learn each other's delay.
- Anything unclear means keep sending. After a stop it listens a few seconds more, so a false stop can be undone.

Which frequency: Rob dislikes replying on the sender's frequency, to avoid QRM, and prefers one heard as clear, but was unsure. Claude's view: for two stations use the sender's, since clear here is not clear there and a second frequency takes two channels; if someone is heard underneath, use a clear spot within about 1 kHz (about 1 dB cost, estimated).

Build order after this: the reply; network version; two-station version; tests on real recordings with a weak return path, crowding and strangers' replies, scored by total time, false stops and missed stops.

refs: explore/reply.py, explore/pauses.py; ground rule settled vs proposed

<!-- dnote:entry 2026-12-26.77188434
timestamp: 2026-12-26T16:26:28-05:00
parent_commit: "e16623f"
headline: "operator's view of our modem: feels like texting, no partial copy, sender can't hear 'done'; small blocks restore the live feel"
-->
## 2026-12-26.77188434 · operator's view of our modem: feels like texting, no partial copy, sender can't hear 'done'; small blocks restore the live feel · e16623f

From the operator's chair, reasoned rather than tried: a contact would feel like texting. It is quick, with no tuning, no accurate clock and no speed to choose, but nothing shows until a whole block decodes.

Weak points for an operator:
- The sender is deaf while sending, so it cannot hear "done". This was the most serious gap and led to the stop design.
- No callsign or message length in the signal; the receiver must be told the size.
- Nobody can join partway: the finder looks only for the start.
- No busy-frequency check. Drifting radios are untested.
- Full power throughout heats the transmitter. If power has to come down for that, the lead over the best rival at -6 dB falls from about 3.4 to 1.8 times.

No partial copy because the code spreads every letter over the whole transmission. Small blocks bring back most of the live feel, for up to about 20% less speed: 32-byte blocks (5 or 6 words) show text every 1.5 s at -6 dB (174 against 208 bit/s) and every 0.5 s at 10 dB (416 against 526). To avoid a "done" per block: send several blocks, pause once, and let the other station say what is still missing. Suggested use: small blocks to chat, large ones for messages. Not built.

refs: explore/find.py, explore/cpm.py; entries 2026-12-26.68397477, 2026-12-26.75958549

<!-- dnote:entry 2026-12-27.50135812
timestamp: 2026-12-27T08:55:35-05:00
marker: decision
parent_commit: "e16623f"
headline: "Stop signal built: 1 s 'done' tied to callsign and message; fixed pause timetable, no 'need more'"
supersedes: ["2026-12-26.77188098"]
-->
## 2026-12-27.50135812 · [decision] · Stop signal built: 1 s 'done' tied to callsign and message; fixed pause timetable, no 'need more' · e16623f

The stop signal is built (explore/stop.py). "Done" is 1 s of our own symbols drawn from a hash of the receiving station's callsign, the message and one of 8 hints (how long to send before the first pause next time). The user asked for the receiver's callsign to be in the mix for a two-station channel, so that two people receiving the same bulletin do not stop each other's sender. Broadcast is left for later.

Changed from the proposal: "need this much more" and the contact number are dropped. Pauses follow a timetable both ends know (first stretch from the hint, 4 s on a first call, then 1.5 times as much in all at each pause); no reply means go on.
Why: letting the receiver ask costs only 1-6% less total time (pauses.py numbers), and with a fixed timetable the ends cannot disagree about where they are.

The receiver answers on the sender's frequency only if it hears nobody there, else on one within 1 kHz it hears as clear. It then checks whether the sender is still sending the known message, and answers again if so, on another frequency.
Detector: a fit must beat what 8 decoy replies score at the same moment; the "still sending" test needed the same rule (it gave false positives without).
No undo for a false stop: block numbers would show the gap. None has been seen.
refs: explore/stop.py:Ear, explore/stop.py:going, explore/exchange.py:two

<!-- dnote:entry 2026-12-27.50136169
timestamp: 2026-12-27T08:55:36-05:00
marker: finding
parent_commit: "e16623f"
headline: "Stop signal scored: no false stops; network stops 1.8 s after first copy; pausing every short block is slower than blind"
-->
## 2026-12-27.50136169 · [finding] · Stop signal scored: no false stops; network stops 1.8 s after first copy; pausing every short block is slower than blind · e16623f

On the scoring recordings the stop signal had no false stops and works in both versions, but with two stations pausing after every 128-byte block takes longer than sending blind.

Detector: nobody replying, 1,080 listens, smallest odds .05; another call's reply to the same message at 0-20 dB, 3,240 listens, smallest odds .0024 (bar 1e-6). Heard 88/96/98/99% at -15/-12/-9/-6 dB.
Network (3 senders, reply 6 dB weaker, separate frequency): with 3 idle listeners 54 of 54 stopped, 1.8 s after the first good copy; with 1 listener 51 of 54.
Two stations, slow radios, reply 6 dB weaker, at -9/-3/3 dB: 71, 72, 72 of 72 blocks; signal needed 6.6/3.6/2.5 s, clock 15.2/8.5/6.6 s. Sending a fixed length that gets 95% through: 11.4/6.3/4.3 s (chosen with hindsight, no confirmation). Quick radios 13.3/7.7/5.7 s. Reply 12 dB weaker: 22.9/10.6/6.9 s. 512-byte blocks 41.3/23.1/16.7 s. 0 false stops in 756 blocks.

For live chat pauses do not matter, since typing is 6-15 times slower than sending. For long messages: several blocks per pause, one reply saying which arrived (not built).
Assumed: decoding ends .3 s after the signal. The Python decoder uses 1-5 s of processor time per 128-byte block. Not tried on real radios.
refs: explore/exchange.py, explore/stop.py:alarms

<!-- dnote:entry 2026-12-27.50136519
timestamp: 2026-12-27T08:55:36-05:00
marker: finding
parent_commit: "e16623f"
headline: "Own text predictor beats all traditional compressors: 3-4 times smaller; AI model better still on pages but slow"
-->
## 2026-12-27.50136519 · [finding] · Own text predictor beats all traditional compressors: 3-4 times smaller; AI model better still on pages but slow · e16623f

Our own pre-trained text predictor plus arithmetic coder beats every traditional compressor tried, at every length, and shrinks text 3-4 times. All messages decode back exactly.

Bits per character: one transmission of a sample contact / plain-English line / page (~3,300 characters) / ten pages:
zip 6.0/6.0/3.9/3.6; brotli 6.1/5.0/3.1/2.9; zstd + dictionary 5.5/4.4/3.3/3.1; JS8Call word table (capitals only) 4.4/3.2/3.4/3.7; PPMd pre-trained 3.6/1.9/2.7/2.8; ours 2.9/1.9/2.3/2.4; ours remembering the contact 2.2; SmolLM2-360M 2.6/1.35/1.3/1.5, 1.65 with memory.

Size: patterns seen 16+ times, 5.8 M entries, about 21 MB if packed (estimate); 64+ times about 6 MB, 1-8% worse than the full 436 MB. Five times more training text (Wikipedia, chat) took pages only from 2.28 to 2.20. A page takes ours about .03 s; the AI model 53 s on one M1 core, and it would need identical arithmetic at both ends.
Limits: no archive of real on-air contacts was found, so contacts are published examples from 11 sources, each tested with its own source left out. Plain lines are from the ham Q&A site used for training (later dates), which flatters ours and pre-trained PPMd. Ours uses floating point: fixed-point needed before two different computers can talk.
Training text is Stack Exchange, CC BY-SA. Downloads stay in explore/squeeze/raw (git-ignored).
refs: explore/squeeze/get.sh, explore/squeeze/pred.py, explore/squeeze/test.py, explore/squeeze/classic.py, explore/squeeze/lm.py

<!-- dnote:entry 2026-12-27.50136864
timestamp: 2026-12-27T08:55:36-05:00
marker: finding
parent_commit: "e16623f"
headline: "Small blocks of 12-96 bytes work; a compressed line takes 0.7 s at 0 dB, 3.4 s at -12 dB"
-->
## 2026-12-27.50136864 · [finding] · Small blocks of 12-96 bytes work; a compressed line takes 0.7 s at 0 dB, 3.4 s at -12 dB · e16623f

Our modem works at small block sizes, so compressing a line really does shorten it. Average seconds per block at -12/-6/0 dB, measured paths, 18 scoring recordings, 36 frames each, place told:
12 bytes 2.1/0.7/0.4; 24 bytes 3.4/1.1/0.7; 48 bytes 5.0/2.0/1.1; 96 bytes 8.5/4.0/2.4. Decoded 94-100%, no wrong answers.
A 100-character line is about 24 bytes compressed, so 2.5-3.5 times quicker than plain text in a 96-byte block.
Not included: finding a new signal (about 1 s on average), pauses, and a way to mark the block size (idea: the receiver tries each).
refs: explore/small.py, explore/compare.py

<!-- dnote:entry 2026-12-27.53800382
timestamp: 2026-12-27T09:56:40-05:00
marker: decision
parent_commit: "e16623f"
headline: "Compression uses nothing from the network: at most a shipped, updatable file built from a corpus of QSOs"
-->
## 2026-12-27.53800382 · [decision] · Compression uses nothing from the network: at most a shipped, updatable file built from a corpus of QSOs · e16623f

Decided by Rob: text compression must not rely on anything from the network. At most, a file of information gleaned from a corpus of QSOs is vendored with the compressor, and it may be updated as the system evolves.

This rules out the callbook idea (loading both stations' callsign, name and town before a contact), which had saved 5.5% on contacts. Memory of the current contact stays: both ends already hold that text.

Proposed by Claude, not confirmed:
- Two shipped files: a rarely changed English table (about 21 MB packed, or 6 MB) and a small editable QSO text file read at startup. An update ships only if it helps on contacts kept out of it.
- Both ends need identical files, so: version 1 stays forever and is used for CQs and first calls; stations then use the newest version both hold; the version is mixed into the checksum, which costs no airtime and rejects a mismatch instead of printing garbage.
- The file holds patterns, not people's conversations: callsigns and personal details removed.
refs: explore/squeeze/pred.py

<!-- dnote:entry 2026-12-27.53800739
timestamp: 2026-12-27T09:56:40-05:00
marker: finding
parent_commit: "e16623f"
headline: "Six ideas from Mahoney's compression book save about 2% on ordinary text and nothing on contacts; not adopted"
-->
## 2026-12-27.53800739 · [finding] · Six ideas from Mahoney's compression book save about 2% on ordinary text and nothing on contacts; not adopted · e16623f

Six ideas from Mahoney's free book, Data Compression Explained (mattmahoney.net/dc/dce.html), made held-out ham Q&A text only about 2% smaller together, and contacts no smaller. The simpler predictor in explore/squeeze/pred.py stays.

Our compressor is of the context-mixing kind (PAQ family; nearest relative lpaq), not PPM. It differs by being trained in advance and by a second memory for the current contact.

Each idea alone, change in size on validation text (1.623 bits per character without any): word families -1.1%, second mixing layer -0.9%, SSE -0.4%, word endings about 0, learned worth of counts +0.3%, line breaks as spaces +0.2%.
Test set, before -> after: single transmission 2.93 -> 2.95, with memory 2.16 -> 2.20, plain-English line 1.88 -> 1.83, page 2.32 -> 2.28.
Why it matters: this kind of compressor looks close to its limit for us; better sample text or a small neural model are the remaining routes (the second is untried).
refs: explore/squeeze/trial/ablate.py, explore/squeeze/trial/final.py, explore/squeeze/trial/classes.py

<!-- dnote:entry 2026-12-27.53801085
timestamp: 2026-12-27T09:56:41-05:00
marker: finding
parent_commit: "e16623f"
headline: "Our QSO sample is 87 made-up transmissions; sample text matters more than method (7 KB saves 19%)"
-->
## 2026-12-27.53801085 · [finding] · Our QSO sample is 87 made-up transmissions; sample text matters more than method (7 KB saves 19%) · e16623f

Our sample of QSO text is poor, so every bits-per-character figure for contacts is provisional. It is 87 transmissions from 11 published sources, about 7,700 characters, all teaching examples and mostly Morse shorthand. No archive of real on-air contacts turned up.

What sample text is worth, bits per character on a source left out, after reading 0/1/2/4/7/10 of the others at startup (average of 3 random orders):
single transmission 3.68/3.49/3.29/3.12/3.00/2.97; remembering the contact 2.54/2.43/2.34/2.26/2.22/2.21.
So about 7 KB of sample contacts saves 19%, far more than any change to the method. It levels off by about 7 sources, probably because the examples resemble each other; that says little about real contacts, which have typos, wandering talk and canned station macros.

Suggested, not decided: decode Morse, PSK31 and RTTY contacts off the air for a few hours, and keep that text out of git like the recordings.
refs: explore/squeeze/data.py, explore/squeeze/trial/final.py

<!-- dnote:entry 2026-12-27.53801431
timestamp: 2026-12-27T09:56:41-05:00
parent_commit: "e16623f"
headline: "How a live contact would work: like texting, typing is the bottleneck; CQ, turn-taking and ID not designed"
-->
## 2026-12-27.53801431 · How a live contact would work: like texting, typing is the bottleneck; CQ, turn-taking and ID not designed · e16623f

How a live contact would work: like texting with delivery ticks. Typing is the slow part: 128 characters take about 38 s to type at 40 words a minute and 2.5-6.6 s of signal to send (3 to -9 dB), so the pauses to listen cost nothing in live chat and the frequency is silent most of the time. A thought exercise, not a test.

Still to design: a CQ has no known receiver, so no "done" can stop it and it needs a fixed length; what happens when both press Enter at once; a length marker for short lines; automatic callsign identification.
Blocks were 128 bytes when this was worked out; smaller ones suit chat (2026-12-27.50136864).
refs: explore/exchange.py, 2026-12-26.77188434

<!-- dnote:entry 2026-12-27.58836291
timestamp: 2026-12-27T11:20:36-05:00
marker: finding
parent_commit: "e16623f"
headline: "Compressor now computes in whole numbers: two independent versions give identical bytes, table 17 MB instead of 436"
-->
## 2026-12-27.58836291 · [finding] · Compressor now computes in whole numbers: two independent versions give identical bytes, table 17 MB instead of 436 · e16623f

The compressor now does everything that decides the transmitted bytes in whole numbers, so two different computers cannot drift apart. Rob asked for this. Message sizes stayed within about 1% of the floating-point version.

Why: the old version used floating-point logs and weights, which may round differently on another processor and garble a message.

- Two versions exist: pred.py (fast) and plain.py (plain Python, nothing to install, no shared code). plain.py is the rule book for ports to other languages.
- check.py holds both to fixed.json, a set of messages with their exact bytes. They agree on Apple and on Intel under Rosetta; no second physical computer or small board has been tried.
- The trained table went from 436 MB in memory to 17 MB (10 bits to recognise a pattern, 6 for what it says), costing about 1% on ordinary text.
- Contact memory now half-forgets old evidence when surprised, which saved about 1.5% on contacts.
- Reading the example contacts once, gently, beats twice: contacts improve and ordinary lines fall from 2.39 to about 2.04 bits per character.

model.bin is git-ignored (17 MB). fixed.json only matches the exact file it was made with, so that file must be shipped, not rebuilt. Retraining on the same Mac gave an identical file; another computer might not.

Gotchas: numba's cache misses changes to functions imported from another file, so train.py is not cached. Installing an Intel Python through uv makes plain `uv run` pick it up; use a separate UV_PYTHON_INSTALL_DIR.

refs: explore/squeeze/pred.py:code, explore/squeeze/plain.py, explore/squeeze/check.py, explore/squeeze/train.py, 2026-12-27.50136519

<!-- dnote:entry 2026-12-27.58836682
timestamp: 2026-12-27T11:20:36-05:00
marker: finding
parent_commit: "e16623f"
headline: "Our compressor beats SMAZ, Unishox2 and BPE on contacts; BPE is simpler but costs 20-35% more airtime"
-->
## 2026-12-27.58836682 · [finding] · Our compressor beats SMAZ, Unishox2 and BPE on contacts; BPE is simpler but costs 20-35% more airtime · e16623f

Our own compressor stays. Of the others recommended by another Claude session, word pieces (BPE) come closest and are simpler to maintain, but cost more airtime on contacts.

Bits per character, then average seconds on the air at -6 dB, on contact transmissions / plain lines / messages up to 40 characters:

| | contact | line | short |
|---|---|---|---|
| SMAZ | 10.0, 5.4 s | 4.8, 4.4 s | 8.5, 1.8 s |
| Unishox2 | 6.3, 3.4 s | 4.9, 4.5 s | 6.6, 1.3 s |
| BPE, 8,000 pieces | 4.25, 2.6 s | 1.86, 2.1 s | 4.2, 1.0 s |
| BPE + packed callsigns | 3.85, 2.4 s | 1.86, 2.1 s | 3.6, 0.9 s |
| ours, as of this comparison | 2.93, 1.95 s | 1.88, 2.2 s | 3.3, 0.84 s |
| ours, remembering the contact | 2.16, 1.5 s | | |

BPE sizes are calculated; no coder was built. Measured with the all-capitals sample contacts, before the callsign and capitalization work. Shoco is unmeasured: its Python package crashes and building it was not possible here.

To make ours maintainable, Claude proposed: whole-number arithmetic (done), a frozen design so updates change only data files (not confirmed by Rob), and test messages with exact bytes (done).

refs: explore/squeeze/trial/rivals.py, explore/squeeze/classic.py, 2026-12-27.50136519

<!-- dnote:entry 2026-12-27.58837043
timestamp: 2026-12-27T11:20:37-05:00
marker: decision
parent_commit: "e16623f"
headline: "Three ways to write (normal capitals preferred, ALL CAPS, no caps) share one reference file"
-->
## 2026-12-27.58837043 · [decision] · Three ways to write (normal capitals preferred, ALL CAPS, no caps) share one reference file · e16623f

Decided by Rob: messages may be written with normal capitalization, in ALL CAPS, or with no capitals, and one reference file serves all three. Normal capitalization is the preferred style (callsigns, Q codes and the like stay in capitals); Rob finds all-caps ugly, but some hams will use it, so it must stay cheap.

How it works: word knowledge ignores case. An all-caps or no-caps message starts with one mark and then sends no capitals at all. The example file is written once, properly capitalized.

Why: reading all-caps practice text without this taught the compressor to expect capitals everywhere, and ordinary lines went from 1.9 to 3.0 bits per character.

Cost today, bits per character, first message / remembering the contact: proper 2.67 / 2.03, all caps 2.60 / 1.94, no caps 2.59 / 1.94.

The sample contacts and practice collections were mostly in capitals, so case.py rewrites them automatically; a few names and places come out wrong.

refs: explore/squeeze/pred.py:lock, explore/squeeze/pred.py:unlock, explore/squeeze/case.py:natural, explore/squeeze/test.py

<!-- dnote:entry 2026-12-27.58837410
timestamp: 2026-12-27T11:20:37-05:00
marker: finding
parent_commit: "e16623f"
headline: "454 simulated Morse contacts from three free collections make our contacts 5-6% smaller"
-->
## 2026-12-27.58837410 · [finding] · 454 simulated Morse contacts from three free collections make our contacts 5-6% smaller · e16623f

Three free collections of simulated Morse contacts make our contacts about 5-6% smaller (first message 2.87 -> 2.69, remembering 2.18 -> 2.07 bits per character); 10 of 11 test sources improved. They are counted three times over in the trained table; reading them all at startup instead hurt ordinary text.

Used: IW5EDI MORSE1 and MORSE2 (198 transmissions), N1EA master_qso_format.txt (548, of which only 136 are not repeats), K7MEM code tests (120). Total 454 distinct, about 105,000 characters.

Not used:
- CWops (cwops.org/?p=3347) and NFARL (nfarl.org/cw) refuse automated downloads; Rob could fetch them in a browser into explore/squeeze/raw/corpus/. Rob then turned to callsigns instead.
- QSO Make (NZART) is a Windows installer, not unpacked or run. "QSO Words 5000" was not found.

Limits: simulated, heavy on British Morse style. Gain was only 1-2% on the PSK31 sample and nothing on JS8. No collection of real off-air contacts was found. Settings were chosen on the same test contacts, so the true gain may be a little smaller. The collections state no licence; only letter statistics reach the table.

refs: explore/squeeze/corpus.py, explore/squeeze/get.sh, 2026-12-27.53801085

<!-- dnote:entry 2026-12-27.58837773
timestamp: 2026-12-27T11:20:37-05:00
marker: decision
parent_commit: "e16623f"
headline: "Compressor learns callsign habits, not a callsign lookup table; callsigns in all training text are replaced"
-->
## 2026-12-27.58837773 · [decision] · Compressor learns callsign habits, not a callsign lookup table; callsigns in all training text are replaced · e16623f

Decided by Rob: the compressor learns the habits of callsigns (prefixes, numbers, suffix lengths, where they sit on the map), and must not be a lookup table of callsigns.

Why: a list of all hams would be large, out of date when shipped, and no help with callsigns not in it. A complete list would reach about 21 bits, a table of habits about 23, so little is lost.

How that is kept true:
- Each callsign from PSK Reporter is counted once per kind of made-up opening, about six times in all. A pattern needs 16 sightings to be stored, so shared habits get in and single stations do not.
- Rob asked for a check that duplicates cause no bias. The main list was clean, but the texts were not: one Q&A member's callsign appeared 357 times (16 callsigns were common enough to be stored whole), and over a third of the practice contacts were British. Callsigns in all training text and in the example file are now replaced by made-up ones that follow real habits. Antenna names such as G5RV are kept.

refs: explore/squeeze/made.py:swap, explore/squeeze/made.py:openings, explore/squeeze/stations.py, 2026-12-27.53800382

<!-- dnote:entry 2026-12-27.58838157
timestamp: 2026-12-27T11:20:38-05:00
marker: finding
parent_commit: "e16623f"
headline: "PSK Reporter statistics cut a grid locator from 30 to 9 bits, a callsign from 38 to 31, a town from 46 to 23"
-->
## 2026-12-27.58838157 · [finding] · PSK Reporter statistics cut a grid locator from 30 to 9 bits, a callsign from 38 to 31, a town from 46 to 23 · e16623f

Learning from PSK Reporter who is on the air and where makes callsigns, grid squares and towns much cheaper. Average bits, for stations never seen in training:

| | before | now |
|---|---|---|
| callsign | 38 | 31 |
| 4-character locator, after a callsign | 30 | 9 |
| locator, after callsign and town | 30 | 7 |
| locator, no callsign yet | 32 | 11 |
| town, after a callsign | 46 | 23 |

Contacts are about 6% smaller for a first message, 3% when remembering. Ordinary lines and pages are about 2% longer.

How: the compressor remembers the prefix and number of the last callsign mentioned and uses them to guess the next word. Towns come from GeoNames, matched to each station's square.

- Rob wants locators to be commonly exchanged, so they matter most. The last two of six characters are close to random and still cost about 9 bits.
- A 1% sample of the spots is enough. Bits per unseen callsign with 5,700 / 15,000 / 45,000 / 49,000 learned: 33.7 / 32.8 / 31.1 / 31.3 (the last is a 10% sample).
- Callsigns are still 8 bits above the 23 a dedicated table would need; giving callsign-like words their own trust levels did not close the gap.
- Limits: one month (April 2023), probably mostly FT8. Locator and town tests use sentences like the training ones, so real messages may gain less.

The spots database (4.1 billion rows, 61 GB, ../psk_reporter_data/spots.ddb) opens only with duckdb 0.8.x.

refs: explore/squeeze/stations.py, explore/squeeze/made.py, explore/squeeze/pred.py:caller, explore/squeeze/test.py

<!-- dnote:entry 2026-12-27.59639107
timestamp: 2026-12-27T11:33:59-05:00
marker: decision
parent_commit: "5569ed1"
headline: "Trained table model.bin and the tuning/scoring recording lists are now in git"
-->
## 2026-12-27.59639107 · [decision] · Trained table model.bin and the tuning/scoring recording lists are now in git · 5569ed1

model.bin, the compressor's trained table, is now in git, because both stations need the identical file and a rebuild on another computer may differ. This changes one detail of 2026-12-27.58836291, which called it git-ignored. Rob approved committing it and pushing to the public repo.

Also in git now: explore/lists/tuning.txt and scoring.txt, the 18 recordings used to choose settings and the 18 used to score our modem. They had existed only in a temporary folder. The recordings themselves (5.8 GB) stay out, so losing this computer would lose them.

Still out of git on purpose: downloaded texts, stations.json (real callsigns) and qso.txt (other people's sample contacts, rebuilt by examples.py). The compressor runs without qso.txt.

Checked from a clean copy of commit 5569ed1: the modem sends and decodes on its own, and the compressor passes check.py once model.bin is present. There is no written specification of either; the formats are defined by explore/cpm.py and explore/squeeze/plain.py.

model.bin holds letter statistics learned partly from Stack Exchange text (CC BY-SA) and practice files with no stated licence.

<!-- dnote:entry 2026-12-27.63480516
timestamp: 2026-12-27T12:38:00-05:00
marker: finding
parent_commit: "ec66b74"
headline: "End to end works: same text back, no wrong text; a page takes 25 s at -6 dB, 16 s at 0 dB; a contact 11 s and 7 s"
supersedes: ["2026-12-26.75958218"]
-->
## 2026-12-27.63480516 · [finding] · End to end works: same text back, no wrong text; a page takes 25 s at -6 dB, 16 s at 0 dB; a contact 11 s and 7 s · ec66b74

The whole chain (text, compressor, modem, fading path plus real band noise, blind find, decode, decompress) returns the same text. A page takes 25 s of signal at -6 dB and 16 s at 0 dB. This replaces the earlier arithmetic for uncompressed pages; that entry's figures for VARA and Data2G still hold for uncompressed text.

Measured paths, 18 scoring recordings, sender on the quietest of 5 random spots. Contact: 704 characters in 8 messages, 22 per cell. Page: Moby Dick, 2,837 characters, 12 per cell.

| SNR | contact chars/s, on air, with pauses | page chars/s, on air, with pauses |
|---|---|---|
| -12 | 25, 28 s, 81 s | 50, 57 s, 89 s |
| -9 | 46, 15, 58 | 80, 36, 61 |
| -6 | 64, 11, 54 | 116, 25, 44 |
| 0 | 106, 7, 44 | 181, 16, 31 |
| 6 | 130, 6, 41 | 219, 13, 26 |

- No wrong text. All arrived from -9 dB up; at -12 dB 5 of 174 contact messages were lost on measured paths, 18 of 174 on simulated ones, no pages. Simulated paths are about 5% slower or less from 0 dB up, 18% (pages) and 49% (contacts) at -12 dB.
- Pauses are reckoned from exchange.py's timetable, every "done" taken as heard.
- Quiet spots typically hold 1 dB less noise than the label. In plain noise a 1,024-byte block runs 104/271/468 bit/s at -12/-6/0 dB.
- A random spot costs contacts 36% of their speed at -6 dB, 12% at 6 dB, and lost 6 of 174 messages at -6 dB.
- S-meter rise in a 3 kHz filter: 0.2 S-units at -6 dB, 0.5 at 0, 1.7 at 10. A 500 Hz filter lets in 7.8 dB less noise.

Practice contacts, no real radios.
refs: explore/talk.py; explore/moby.txt; ground rule SNR; results not kept in git

<!-- dnote:entry 2026-12-27.63480894
timestamp: 2026-12-27T12:38:00-05:00
marker: finding
parent_commit: "ec66b74"
headline: "Receiver tells the block size from the signal alone, but only if each size is scrambled differently (zero padding fooled it)"
-->
## 2026-12-27.63480894 · [finding] · Receiver tells the block size from the signal alone, but only if each size is scrambled differently (zero padding fooled it) · ec66b74

The receiver can tell a block's size from the signal alone, so no size marker is needed, but only if each size is scrambled differently. Built in talk.py as part of the end-to-end test; not yet put to Rob as a design choice.

One message is one block, padded with zeros to one of 16 sizes from 8 to 1,536 bytes (the compressor ignores trailing zeros). For each size, the receiver checks whether the two halves of the code and the plain bits agree about the message. In a traced 1,024-byte block the right size rose from 8 to 37 standard deviations while wrong ones stayed near 5.

- Gotcha: zero padding makes bits lean to 0, and all zeros is a valid message at every size. Wrong sizes scored over 11 and the receiver locked on to them, losing strong signals. Cure: mask the bytes with a pattern that depends on the size. After it, no losses from -9 dB up.
- Dead end: ruling a size out for good after much signal without a sign of it. It dropped the right size in fades and lost messages.
- Whole pages as one block fit the existing pause and "done" scheme, so several blocks per pause are not needed below about 1,500 bytes.
- Blind against told place and size: pages the same (3 pages at each of 2 levels), contacts 25% slower at -6 dB (64 against 85 chars/s) and 22% at 6 dB. The cause is the finder, which needs at least .5 s to notice a signal. Once in contact, a receiver could look only near the known frequency; not built.

refs: explore/talk.py:mask, explore/talk.py:fits, explore/talk.py:hear, explore/cpm.py:begin

<!-- dnote:entry 2026-12-27.63481269
timestamp: 2026-12-27T12:38:01-05:00
marker: finding
parent_commit: "ec66b74"
headline: "Python receiver keeps up on one core: 16-20% of airtime for contacts, 63-70% for pages"
-->
## 2026-12-27.63481269 · [finding] · Python receiver keeps up on one core: 16-20% of airtime for contacts, 63-70% for pages · ec66b74

Our Python receiver keeps up with one signal on one M1 Pro core. Everything together takes 16-20% of the airtime for contacts and 63-70% for pages on measured paths; compressing and modulating take under 1%, and listening for signals in 8 kHz of band 2%.

- Wait after the signal ends: about .02-.08 s for contact messages, .3-2.4 s for pages. The pause timetable assumes .3 s, so pages do not meet it yet.
- Most of the cost is trying again every 5% more signal. One full try costs only about 1-6% of the signal's length, so trying just at the pauses should cut the total a lot (not tried).
- What helped: one first look shared by all sizes, no full try until enough bits have been heard, and no more trying of other sizes once one is certain.
- Building a code for large blocks was slow; now compiled, about .8 s for 1,536 bytes instead of some 5 s for 1,024, with identical results. 48 receptions through old and new cpm.py and gmsk.py matched exactly.

Processor time with six jobs running; two jobs at a time gave about the same shares.
refs: explore/talk.py:hear, explore/talk.py:worth, explore/gmsk.py:apart; earlier decoding cost in 2026-12-27.50136169

<!-- dnote:entry 2026-12-27.63481637
timestamp: 2026-12-27T12:38:01-05:00
marker: finding
parent_commit: "ec66b74"
headline: "Against a good CW operator: contacts 7-8 times sooner by the clock on good signals; CW speed by SNR is estimated"
-->
## 2026-12-27.63481637 · [finding] · Against a good CW operator: contacts 7-8 times sooner by the clock on good signals; CW speed by SNR is estimated · ec66b74

Against a seasoned CW operator our mode finishes a contact about 7-8 times sooner by the clock on good signals (50 times or more in airtime), and even our contact at -12 dB (81 s) beats CW on a strong signal (5.3 min).

Same texts keyed in Morse, exact counts (PARIS = 50 dots): contact 319 s at 25 wpm, 228 s at 35; page 19.5 min at 25 wpm.

| SNR in 3 kHz | CW, estimated | contact, CW | ours, with pauses |
|---|---|---|---|
| -9 | callsigns and reports | not practical | 58 s |
| -6 | 10 wpm, all sent twice | 27 min | 54 s |
| -3 | 10 wpm | 13 min | 49 s |
| 0 | 20 wpm | 6.6 min | 44 s |
| 3-10 | 25 wpm | 5.3 min | 41-43 s |

The CW speed at each strength is an estimate, good to several dB, not a test. Built from: near-perfect random groups at 20-25 wpm need 9.2 dB in 100 Hz, -5.6 dB in 3 kHz (Siwiak and Pontius, QST December 2013); 7 dB more for fading (ITU-R F.339-8, aural Morse at 8 baud, 31 against 38 dB/Hz); 3 dB gained per halving of speed or per repeat (assumed). Compared at equal key-down power.

May be unfair to the best operators: familiar exchanges copy below the QST figure, and satellite listening tests reached about -16 dB in 3 kHz (key-down) for 10 wpm digits sent three times (W2RS, by way of PA3FWM). CW also gives each letter as it comes and lets the other station break in; ours shows nothing until the block decodes.
refs: explore/cw.py, explore/talk.py

<!-- dnote:entry 2026-12-27.75725854
timestamp: 2026-12-27T16:02:05-05:00
marker: finding
parent_commit: "157d549"
headline: "Rust port matches the Python piece by piece: compressor and transmitter byte for byte, decoder same airtime on 236 signals, 12-20x less computing"
-->
## 2026-12-27.75725854 · [finding] · Rust port matches the Python piece by piece: compressor and transmitter byte for byte, decoder same airtime on 236 signals, 12-20x less computing · 157d549

The Rust workspace native/ reproduces the Python piece by piece. Compressor (squeeze): same bytes on the 27 fixed messages and 100 more, same output on 274 garbage inputs. Transmitter (tx): numpy's random generator, turbo code, symbols and waveform for all 16 sizes and the stop pattern all equal reference values taken from the Python modem. Decoder (rx), place and size given, 236 corpus signals: all read, none wrong, seconds of signal equal to Python's on every row (contacts 2.15/1.08/0.74/0.61 s at -12/-6/0/6 dB; pages 66.6/26.9/16.8/13.3).

Why bit for bit: the signal format is defined by numpy draws, so the generator itself had to be ported (SeedSequence, PCG64, bounded integers, shuffle).

Computing, decoder alone, one M1 core: a contact at -12 dB takes 1.87 s in Python and about 0.09-0.16 s in Rust; a page 54.6 s against 3.2-4.4 s (Rust timed with other jobs running).

Gotcha: in single precision, 1 - p rounds to 0 for odds near +-30, which made pages decode one try late until both sides were worked out directly.

Not in git: native/squeeze/tests/extra.txt (its garbage cases come out as callsign-like text); its test skips without it.

refs: commit 157d549; native/NOTES.md; native/tools/ref.py, corpus.py; native/tx/tests/ref.rs; native/squeeze/tests/fixed.rs; native/rx/src/recv.rs:phases; `fountain corpus DIR --python`

<!-- dnote:entry 2026-12-27.75726250
timestamp: 2026-12-27T16:02:06-05:00
marker: finding
parent_commit: "157d549"
headline: "Rust whole-band receiver, told nothing: 275 of 288 signals read on 18 recordings, none wrong (Python search finds 279)"
-->
## 2026-12-27.75726250 · [finding] · Rust whole-band receiver, told nothing: 275 of 288 signals read on 18 recordings, none wrong (Python search finds 279) · 157d549

The Rust receiver finds and reads our signals anywhere in a wide band without being told where. On 18 real 48 kHz recordings with 288 signals added at -12 to 0 dB it finds 275 and reads 275, none wrong (Python search: 279; Python decoder told the place: 283). On two 192 kHz files with 128 signals, lean search: 118 found, 116 read.

Design, new rather than a port of find.py: the input is split into channels 1.6 kHz apart; a first look fits the known runs at every time and frequency step with one FFT per frame, after cutting down any 44 Hz bin over 8 times the channel's median (without that, FT8 gives 100 times more false finds); a second look on a narrow stream with loud spots removed confirms; confirmed signals are read on worker threads.

Signal needed where both read: 7.25/4.86/3.48/1.68 s at -12/-9/-6/0 dB against 6.83/4.27/3.20/1.49 for Python told the place. Noticing, not decoding, sets the time for 83 of the 275 (noticed after 0.9 s at 0 dB, 3.5 s at -12 dB).

Gotchas: the give-up rules must be judged on the signal's own time, not whenever a worker thread gets to them (that race lost 7 of 288). With one worker and a file fed at full speed only 269 are found: a hit within 250 Hz of a signal still being read is passed over. A very strong signal is also read faintly 3,200 Hz to the side.

The thresholds were set by eye on six files and held on all 18.

refs: commit 157d549; native/rx/src/band.rs, search.rs, confirm.rs, track.rs, whole.rs; native/tools/wide.py; native/NOTES.md

<!-- dnote:entry 2026-12-27.75726620
timestamp: 2026-12-27T16:02:06-05:00
marker: finding
parent_commit: "157d549"
headline: "Whole receiver costs 0.04 of an M1 core at 48 kHz, 0.04-0.08 at 192 kHz; ARM builds run in Docker; no real Pi run, Pi speed is a projection"
-->
## 2026-12-27.75726620 · [finding] · Whole receiver costs 0.04 of an M1 core at 48 kHz, 0.04-0.08 at 192 kHz; ARM builds run in Docker; no real Pi run, Pi speed is a projection · 157d549

Computing for the whole Rust receiver, one M1 Pro core, per second of band: 48 kHz 0.040 in all (search 0.014, second looks 0.005, reading 0.020; 18 recordings); 192 kHz, self-made test band with 24 signals, 0.083 with the full search and 0.043 lean. The Python search alone took 0.66-0.71 at 192 kHz. The Rust search alone at 192 kHz: 0.047 full, 0.020 lean on one core, and it spreads over cores (0.017 and 0.008 by the clock on four).

Nothing has run on a real Pi. Known instead: static Linux builds for 64-bit and 32-bit ARM run and decode in Docker on the Mac (64-bit: 24 of 24 read in a container held to 4 cores and 512 MB, 60 MB used; 32-bit under emulation: 4 of 4). Docker says nothing about Pi speed. A live-paced 192 kHz run confined to the Mac's two small cores at background priority kept up: search at most 0.14 s behind, 58 of 64 read (the Python search also found 58).

Projection only, from core speeds recalled, not measured (Pi 5 core about a third of an M1 core, Pi 4 0.13, Zero 2 W 0.055): lean 192 kHz would take about a fifth of a Zero 2 W. Running `fountain bench` on a Pi gives the real answer; its yes is a little optimistic because its band has no FT8 or carriers.

Why the search got cheap: fits kept as bytes, each window built on the shorter one, eight channels side by side in registers. Hits unchanged: 36 of 40 dumps identical, the rest differ in the second decimal.

refs: commit 157d549; native/rx/src/search.rs, lanes.rs; native/app/src/bench.rs; native/NOTES.md

<!-- dnote:entry 2026-12-27.75733811
timestamp: 2026-12-27T16:02:13-05:00
marker: finding
parent_commit: "157d549"
headline: "First-look soft bits claim 2-5x too much at -12 dB; scaling them by a self-check cuts signal needed 3-5% there, no loss elsewhere (Rust only)"
-->
## 2026-12-27.75733811 · [finding] · First-look soft bits claim 2-5x too much at -12 dB; scaling them by a self-check cuts signal needed 3-5% there, no loss elsewhere (Rust only) · 157d549

At low SNR the receiver's first-look soft bits claim more than they deliver, and scaling them down before decoding cuts the signal needed at -12 dB by 3% for contacts and 5% for pages, with no loss at -6 dB and up (236 corpus signals, place and size given: contacts 2.15 -> 2.08 s, pages 66.6 -> 63.3 s). Only the Rust decoder has this; the Python does not.

The measure: for honest soft bits, how often the code's two halves and the plain bits agree equals how often they claim to. That ratio is 1.0 at 0 dB and up, about 0.6 at -6 dB and 0.2-0.45 at -12 dB. Before each decoding pass the bits are multiplied by a scale, moved in two steps of scale *= ratio^0.5, floor 0.3.

Why a self-check: an over-confident input hurts a turbo decoder, but a fixed scale of 0.4-0.7 that helped at -12 dB cost 3-7% at 0 dB and up. Exponents 0.3-0.7 and 1-4 steps gave the same result; exponent 1 was slightly worse.

Side effects: the scaled bits give an honest count of bits known, about 1.0 of the bits needed at the moment of reading at every SNR (the raw count ran from 1.0 to 2.0); and a wrong block size mostly drives the scale to its floor, which helps tell it apart.

Not done: the same over-confidence inside the first look itself is untouched (its passes only damp the odds with a square root).

refs: commit 157d549; native/rx/src/recv.rs:honesty, attempt; `fountain corpus DIR` against `fountain corpus DIR --python`; native/NOTES.md

<!-- dnote:entry 2026-12-27.75734190
timestamp: 2026-12-27T16:02:14-05:00
marker: finding
parent_commit: "157d549"
headline: "96% of full decoding effort went into failed tries; giving up early and trying three sizes cuts reading cost a third and airtime 7% at -12 dB"
-->
## 2026-12-27.75734190 · [finding] · 96% of full decoding effort went into failed tries; giving up early and trying three sizes cuts reading cost a third and airtime 7% at -12 dB · 157d549

Reading one found signal: 96% of the listens spent in full decoding tries went into tries that failed, 73% on wrong guesses of the block size and 23% on the right size too early (236 corpus signals, size not given). After the changes below, reading costs 3-4% of a signal's airtime on an M1 core (was 5-6%), and contacts at -12 dB need 2.17 s instead of 2.34 (Python blind 2.83, told 2.08).

What was learnt: the size test (talk.fits) cannot be a sharp gate. On wrong sizes its spread is 1.6-2.2, not 1, because its terms share parity checks; for small blocks at -12 dB the right size often scores below zero until just before it can be read.

What was done: a full try is given up early when the bits honestly hold under 0.75 of what is needed, or look like a wrong size, or from the third pass the decoder stops getting surer. Listens in full tries fell to a quarter; about 3% of signals are read one try later. With failures cheap, the best three sizes scoring over 0 are tried instead of the best two over 3; big blocks must score over 0.06 sqrt(bits) - 1.

Rejected: re-listening only to the last few seconds on each try saves a third of the work on pages but costs about 2.5% more signal. It is in the code, switched off.

For slow computers, a try that comes late uses all the signal there is, so they make fewer tries rather than fall behind.

refs: commit 157d549; native/rx/src/recv.rs:attempt, worth; native/rx/src/track.rs:advance; `fountain corpus DIR --track --whole`; native/NOTES.md

<!-- dnote:entry 2026-12-27.75734566
timestamp: 2026-12-27T16:02:14-05:00
parent_commit: "157d549"
headline: "fountain program has say, hear, live, bench and stop commands; text and stop listener agree with the Python both ways"
-->
## 2026-12-27.75734566 · fountain program has say, hear, live, bench and stop commands; text and stop listener agree with the Python both ways · 157d549

The fountain program now does the whole job from the command line: say (text to a WAV), hear (a WAV to text), live (raw I/Q on standard input from any radio's own program, messages printed as they are read), bench (makes its own test band and says whether the machine keeps up), stop (listens for the "done" reply).

Checked against the Python. Text to block: byte for byte on 63 texts over all 16 sizes. Rust-sent signals read by Python: 12 of 12 with the place given, 6 of 6 blind. Python-sent signals read by the Rust whole-band receiver: 18 of 18. Stop listener on 131 synthetic stretches: same hint, slot and start wherever Python's odds are under 1e-3, odds equal to four decimal places, 0.014 s a listen against Python's 0.050.

Limits: the text checks used plain added noise, with no fading and no real recordings. live has only been fed recordings through a pipe, never a radio.

How text becomes a block: the compressor is primed with model.bin, the example contacts in qso.txt and every earlier message of the contact; the smallest of the 16 sizes that fits is zero-filled, then masked; there is no end marker.

refs: commit 157d549; native/app/src/text.rs, live.rs, bench.rs, stopcmd.rs; native/rx/src/stop.rs; native/tools/stop_ref.py; native/rx/examples/stopcheck.rs; native/NOTES.md

<!-- dnote:entry 2026-12-27.75734938
timestamp: 2026-12-27T16:02:14-05:00
marker: finding
parent_commit: "157d549"
headline: "A receiver that missed an earlier message of a contact decodes the next as nonsense and cannot tell; recompressing as a check fails"
-->
## 2026-12-27.75734938 · [finding] · A receiver that missed an earlier message of a contact decodes the next as nonsense and cannot tell; recompressing as a check fails · 157d549

A receiver that missed an earlier message of a contact decodes the next one as nonsense and cannot tell. The checksum covers the block, not the compressor's history, and the text only comes out right when both ends have read the same earlier messages.

Tried as a check: recompress the decoded text and compare it with the block. A model that had missed two messages still passed 121 of 175 blocks, so that does not work.

Ways out, Claude's suggestions, nothing decided: a few bits in the block that identify the history (a change to the message format), or messages that do not lean on earlier ones, at some cost in size.

Open points from the same work: the receiver cannot tell which contact a message belongs to, so hear and live read every message as the first of its own contact unless told otherwise. Both ends need the same qso.txt, which is gitignored; --plain does without it at both ends.

refs: commit 157d549; native/app/src/text.rs:unpack, hear; explore/squeeze/pred.py; entry 2026-12-27.53801431

<!-- dnote:entry 2026-12-27.75911509
timestamp: 2026-12-27T16:05:11-05:00
parent_commit: "157d549"
headline: "Rust receiver, measurements along the way: first version's 246 false tracks and what fixed them, 192 kHz full search, speed-ups, reading by SNR"
-->
## 2026-12-27.75911509 · Rust receiver, measurements along the way: first version's 246 false tracks and what fixed them, 192 kHz full search, speed-ups, reading by SNR · 157d549

Measurements from the day the Rust receiver was built that the summary entries leave out. All on one M1 Pro core; later entries hold the final figures.

Whole band, first version, 18 recordings: 266 found, 265 read, but 246 false or unfinished tracks, 114,253 second looks, 0.50 core per second of 48 kHz. What fixed it: the second look on a narrow stream with loud narrow spots removed (false tracks fell to the Python's rate); cutting down any 44 Hz bin over 8 times the channel median (raw hits in one busy 7 MHz file 198,561 -> 2,086); telling a live signal by whether its known runs still fit (37-76 with a -12 dB signal there, 8-17 after it ends) instead of by fitted strength against noise, which cannot tell.

192 kHz, two files, 128 signals, before the later decoder changes: full search 120 found (Python 118), 120 read; lean 118 found, 117 read.

Cost at 48 kHz over the day: 0.064 -> 0.056 -> 0.040 core per second of band.

Decoder speed-ups: path fit 259 -> 27 ns a sample (sums gathered per knot interval); turbo decoder 100-248 -> 16-20 ns a bit.

Reading alone, size not given, seconds of signal at -12/-6/0/6 dB: contacts 2.17/1.10/0.75/0.63 (Python blind 2.83/1.35/0.85/0.73); pages 63.6/26.6/17.0/13.7 (Python blind 67.1/27.1/16.8/13.3).

A small Mac core at background priority is 6.5-7.6 times slower than a big one. Live 192 kHz lean on two of them: 0.66 of one such core in all (search 0.25, reading 0.35).

refs: entries 2026-12-27.75726250, 2026-12-27.75726620, 2026-12-27.75734190; native/rx/src/confirm.rs:Runs::present; native/rx/src/search.rs

<!-- dnote:entry 2026-12-27.75911895
timestamp: 2026-12-27T16:05:11-05:00
parent_commit: "157d549"
headline: "Rust transmitter and receiver: what is missing, untested or not yet tried (no real Pi, radio or drifting clocks; joining partway; CQ)"
-->
## 2026-12-27.75911895 · Rust transmitter and receiver: what is missing, untested or not yet tried (no real Pi, radio or drifting clocks; joining partway; CQ) · 157d549

What the Rust transmitter and receiver do not yet do, or have not been tried on, as of 27 Dec 2026.

Never run: on a real Pi; with a real radio (live has only been fed recordings through a pipe); with a transmitter on the air; on Windows (not linked from the Mac); on the tuning list of recordings (the thresholds were set and checked on the scoring list only).

Missing from the design or the port: joining a signal partway (the search looks for a signal's start only); CQ and turn-taking; any rule for overload beyond late tries using all the signal there is.

Untested: sender and receiver clocks that differ. A long page from a cheap sound card may drift by more than the receiver allows.

Known weak spots: strong short signals are noticed only after 0.6-1.0 s; on a slow computer a signal within 250 Hz of one still being read is passed over; a very strong signal's faint copy 3,200 Hz to the side is hidden by hear and live, not prevented; first looks at 5% steps (three listens over everything so far) are now most of the reading cost.

Ideas not tried: a quarter-second first window with an early second look, to notice strong signals at about 0.35 s; channels 1.5 times oversampled instead of 2; an armv6 build (arm-unknown-linux-musleabihf) for the original Pi Zero, which on paper could manage 48 kHz with the lean search; redoing the Docker test at a Pi's share of a core with `rx FILE.wav --live` on a ready-made recording (bench makes its band inside the same budget, so that test was unfair).

refs: _dnote_/references/native.md; native/rx/src/whole.rs:near; native/rx/src/confirm.rs; entries 2026-12-27.75726250, 2026-12-27.75726620

<!-- dnote:entry 2026-12-27.75912275
timestamp: 2026-12-27T16:05:12-05:00
parent_commit: "157d549"
headline: "Porting gotchas: Python quirks that must be kept (unused random draw, take on bad blocks) and Rust and tool traps"
-->
## 2026-12-27.75912275 · Porting gotchas: Python quirks that must be kept (unused random draw, take on bad blocks) and Rust and tool traps · 157d549

Things that cost time while porting the Python to Rust, so the next port does not pay again.

The Python's behaviour that must be kept:
- pred.take on an empty or corrupt code still teaches the receiver's model junk. Call it (Model::take) only on blocks whose checksum passed; text.rs:unpack does.
- Code.__init__ makes a random draw it never uses; it moves the generator, so it must stay.
- A known run that starts in the last 5 symbols of a frame keeps random phases.
- Python's strip() also removes the characters 0x1c-0x1f; tx::stop::pattern does the same to callsigns.
- numpy's default_rng: bounded whole numbers by Lemire's method, shuffle by mask-and-redraw, small types drawn from a buffer. All three had to be copied for the same symbols to come out.

Rust and tools:
- Single precision: 1 - p rounds to 0 for odds near +-30; work out both sides directly (recv.rs:phases).
- Sums and maxima over floats are not vectorized by the compiler unless written lane by lane.
- serde_json without its float_roundtrip feature can miss the last bit of a decimal: exact comparisons with Python must carry raw bits, not decimals.
- cargo may not rebuild a file copied in with an old timestamp: touch it.
- /usr/bin/sample must be called by its full path here; a Python script of the same name shadows it.
- fountain find panics with "Broken pipe" when piped into head; harmless.
- Two cargo builds in one workspace clobber each other: helper agents each need their own copy.

refs: native/tx/src/npr.rs, code.rs, stop.rs; native/rx/src/recv.rs:phases; native/app/src/text.rs:unpack; entry 2026-12-27.75725854

<!-- dnote:entry 2026-12-27.75912655
timestamp: 2026-12-27T16:05:12-05:00
marker: decision
parent_commit: "157d549"
headline: "Working notes files are transient: native/NOTES.md retired, its content moved to a dnote reference document and the log"
-->
## 2026-12-27.75912655 · [decision] · Working notes files are transient: native/NOTES.md retired, its content moved to a dnote reference document and the log · 157d549

Rob's decision: working notes files are transient. Anything worth keeping goes into dnote: how-things-are into a reference document, results and lessons into the log, what each file is for into state. Claude had kept native/NOTES.md as the durable record of the Rust work and pointed other entries at it; that was the mistake.

Done: native/NOTES.md is removed. Its content now lives in:
- _dnote_/references/native.md: crates, the receiver's modules, the fountain commands, how to make the test data, how to run the checks, building for other machines.
- Entries 2026-12-27.75725854 (port matches Python), .75726250 (whole-band result), .75726620 (computing, Pi status), .75733811 (honest soft bits), .75734190 (failed tries), .75734566 (commands), .75734938 (missed-message problem).
- Three entries written with this one: measurements along the way, what is missing or untried, and porting gotchas.

Those seven earlier entries name native/NOTES.md in their refs lines; read _dnote_/references/native.md instead. The file as it last stood is in commit 157d549.

Also moved out of the session's scratch folder so it is not lost: native/tools/sum.awk, which adds up `fountain rx` output over many files.

refs: _dnote_/references/native.md; commit 157d549 (last copy of native/NOTES.md); native/tools/sum.awk

<!-- dnote:entry 2026-12-27.77272622
timestamp: 2026-12-27T16:27:52-05:00
marker: finding
parent_commit: "7f0654c"
headline: "Held to a Pi-sized share of the Mac in Docker, the live receiver keeps up down to the Zero 2 W's share with unchanged results"
-->
## 2026-12-27.77272622 · [finding] · Held to a Pi-sized share of the Mac in Docker, the live receiver keeps up down to the Zero 2 W's share with unchanged results · 7f0654c

Held to a Pi-sized share of the Mac in Docker, the receiver keeps up with a live band down to the Zero 2 W's share and gives the same results as at full speed. At a quarter of that share it does not.

A ready-made 120 s recording played no faster than the clock (`fountain rx FILE.wav --live`), 64 signals in the 192 kHz one and 16 in the 48 kHz one, container capped at 512 MB. Share is of one M1 core; one Docker core ran the search at about the speed of one Mac core.

| Share | Stands for | 48 kHz full | 48 kHz lean | 192 kHz full | 192 kHz lean |
|---|---|---|---|---|---|
| 1.33 | Pi 5 | | | 61 read, 0.05 s behind | 59 read, 0.04 s |
| 0.52 | Pi 4 | 16 read, 0.04 s | | 61 read, 0.08 s | 59 read, 0.06 s |
| 0.22 | Zero 2 W | 16 read, 0.10 s | 16 read, 0.12 s | not run | 59 read, 2.9 s at worst |
| 0.05 | original Zero, a guess | | fell 111 s behind, 0 read | | |

None read wrongly anywhere. Unpaced on the Mac the same files give 61 (full) and 59 (lean) of 64, and 16 of 16.

What this does not show: the shares rest on recalled speed ratios (Pi 5 core 1/3 of an M1 core, Pi 4 0.13, Zero 2 W 0.055, four cores each), not on a measurement. Docker gives the share in bursts on one fast core, where a Pi has four slow ones, slower memory and may throttle when hot. Still nothing has run on a real Pi.

Also: the ARMv6 build for the original Pi Zero (target arm-unknown-linux-musleabihf) links and reads 4 of 4 under emulation. This replaces the earlier Docker budget test, which was invalid because `bench` made its band inside the same share.

refs: _dnote_/references/native.md (Other machines); native/app/src/main.rs (rx --live); entry 2026-12-27.75726620

<!-- dnote:entry 2026-12-27.78686901
timestamp: 2026-12-27T16:51:26-05:00
parent_commit: "7f0654c"
headline: "Missed-message problem spares the addressed station while the stop signal works; it bites late joiners and monitors. Rob: consider per-message compression"
-->
## 2026-12-27.78686901 · Missed-message problem spares the addressed station while the stop signal works; it bites late joiners and monitors. Rob: consider per-message compression · 7f0654c

The missed-message problem does not touch the two stations of a contact while the stop signal works: the sender keeps sending until "done" arrives, so the station addressed reads every message and its compressor history stays in step. It bites everyone else: a station that joins partway, anyone monitoring the band (which is what the whole-band receiver is for), and the addressed station when the sender stops without a true "done" (a false stop detection, or the operator giving up).

Why this is recorded: Claude had called it the biggest open hole for keyboard chat; Rob pointed out that the fountain scheme was meant to prevent missed messages, and for the addressed station it does. The hole is one layer up, in the compressor leaning on earlier messages, not in the radio link.

Direction, Rob's, not yet a decision: once the Rust work is wrapped up, consider compressing each message by itself, so that no message leans on earlier ones. The cost in message size has not been measured. The other way out noted earlier, a few bits in the block that identify the history, stays open.

refs: entry 2026-12-27.75734938; explore/squeeze/pred.py; native/app/src/text.rs:unpack

<!-- dnote:entry 2026-12-27.79736436
timestamp: 2026-12-27T17:08:56-05:00
marker: finding
parent_commit: "cc5ee6a"
headline: "Compressing each message by itself costs 31% more bytes but only about 13% more airtime, and nothing noticeable by the clock"
-->
## 2026-12-27.79736436 · [finding] · Compressing each message by itself costs 31% more bytes but only about 13% more airtime, and nothing noticeable by the clock · cc5ee6a

Compressing each message by itself, instead of leaning on the contact's earlier messages, costs about 13% more airtime. Messages come out 31% larger, 30 bytes against 22.8 on average; in block sizes that is 27% more bits to send.

Airtime grows less than size because part of it is fixed: the finder needs about .5 s to notice a signal at all.

22 practice contacts, 174 messages, talk.py, measured paths, one run each way:

| SNR | seconds on air per contact, leaning / alone | with pauses (reckoned) |
|---|---|---|
| -12 | 28.0 / 31.4 | 82.7 / 81.4 |
| -6 | 11.2 / 12.6 | 53.0 / 55.2 |
| 0 | 6.8 / 7.7 | 43.6 / 43.9 |
| 6 | 5.5 / 6.2 | 41.4 / 40.7 |

Lost: 4 of 174 leaning and 5 alone at -12 dB, none from -6 dB up. No wrong text.

Extra bytes by place in the contact: 1st message none, 2nd 23%, 3rd 21%, 4th 40%, later ones 38%. Without the example contacts (qso.txt) as well, 46% more than leaning.

These replace the contact figures in 2026-12-27.63480516; its page figures still hold, since a page was always sent cold.

refs: explore/talk.py:one; 2026-12-27.78686901, where this cost was still unmeasured

<!-- dnote:entry 2026-12-27.79736847
timestamp: 2026-12-27T17:08:56-05:00
marker: decision
parent_commit: "cc5ee6a"
headline: "Every packet is readable on its own: messages no longer lean on a contact's earlier ones, in Rust and Python"
supersedes: ["2026-12-27.78686901", "2026-12-27.75734938"]
-->
## 2026-12-27.79736847 · [decision] · Every packet is readable on its own: messages no longer lean on a contact's earlier ones, in Rust and Python · cc5ee6a

Every packet must be readable on its own: Rob's decision, now built in both the Rust and the Python. Each message is compressed by a fresh copy of the model, which has read only model.bin and the example contacts in qso.txt, never the contact's earlier messages.

Why: the text of a receiver that had missed a message came out as nonsense with no sign of it, which hit late joiners and band monitors. The cost, about 13% more airtime, is in 2026-12-27.79736436. Rejected: keeping the history and adding a few bits to the block that identify it, which would only have told a receiver that it could not read the message.

- The compressor itself did not change, so model.bin stays. On the air a contact's first message and pages are as before; later messages are not, and an older copy of the program reads them as nonsense.
- fountain say and hear lose --after and --contact. pack and unpack no longer change the model they are given.
- Still open: both ends need the same model.bin and qso.txt, and nothing in the block shows it if they differ. qso.txt is gitignored; --plain at both ends does without it.

Checked: all Rust tests, with a new one that reads blocks last to first and one alone; 147 texts give the same block in Rust and Python; talk.py at 0 and 6 dB read 348 of 348.

refs: native/app/src/text.rs:pack, unpack, every_block_alone; explore/talk.py:one; explore/squeeze/pred.py:Model

<!-- dnote:entry 2026-12-28.00047143
timestamp: 2026-12-27T19:00:47-05:00
marker: finding
parent_commit: "66effc8"
headline: "Airtime by message length: flat to 100 characters, then about 1 s per 100 at -6 dB; splitting below 500 characters costs airtime"
-->
## 2026-12-28.00047143 · [finding] · Airtime by message length: flat to 100 characters, then about 1 s per 100 at -6 dB; splitting below 500 characters costs airtime · 66effc8

Seconds of signal until a message is read, by its length: flat near the finder's half second up to about 100 characters, then growing in step with length, about 1 s per 100 characters at -6 dB.

Everyday English (chat lines of test.json joined), each message compressed by itself, blind receiver, measured paths, 27 recordings. Mean seconds on air at -12/-6/0/6 dB:

| chars | n | packet, bytes | seconds |
|---|---|---|---|
| 20 | 36 | 9 | 3.1 / 1.3 / 0.7 / 0.6 |
| 50 | 36 | 17 | 2.8 / 1.3 / 0.8 / 0.7 |
| 100 | 36 | 31 | 3.5 / 1.6 / 0.8 / 0.7 |
| 200 | 30 | 66 | 5.8 / 2.7 / 1.4 / 1.1 |
| 500 | 18 | 156 | 10.3 / 4.4 / 2.7 / 2.2 |
| 1,000 | 12 | 299 | 22.1 / 8.8 / 5.3 / 4.4 |
| 2,000 | 8 | 608 | 46.5 / 20.1 / 12.3 / 9.5 |

- Lost 5 of 176 at -12 dB, 1 at -6 dB, none above; none wrong. At 100 characters and -6 dB half are read within 1.0 s, 90% within 2.5 s.
- Data bits sent over the packet's own bits: 500 characters 5.6/2.4/1.5/1.2 times, 20 characters 23/9.8/5.1/4.2.
- Splitting 2,000 characters into separate 500-character messages costs no more airtime (18 against 20 s at -6 dB, within noise); into 100-character ones 31 s. Each piece counted as a fresh transmission. Compression loses little: 2.0 bits a character at 2,000, 2.1 at 500, 2.2 at 100, 2.6 at 20.
- Padding is 12-18% of a packet, 23% at 20 characters.

Why shorter packets do not help: the stream already weighs every symbol by how well it was heard, so a fade costs time, not a packet.

refs: explore/talk.py:one; the sweep script is outside git (scratchpad sweep.py)

<!-- dnote:entry 2026-12-28.00047544
timestamp: 2026-12-27T19:00:47-05:00
marker: finding
parent_commit: "66effc8"
headline: "Padding treated as known bits saves about 6% airtime on contacts and 4% on pages; the decoder can find the padding itself"
-->
## 2026-12-28.00047544 · [finding] · Padding treated as known bits saves about 6% airtime on contacts and 4% on pages; the decoder can find the padding itself · 66effc8

Telling the decoder that padding bits are known saves about 6% of airtime on contacts and 4% on pages, with nothing changed on the air. The decoder can estimate where the padding starts as well as if told. Not in the repo yet.

Rust receiver, the 236 corpus signals, each against itself, tries 1% apart, whole-band (track) mode. Change in seconds of signal at -12/-6/0/6 dB:

| | told the end | estimated | fixed lean |
|---|---|---|---|
| contacts, 53 each | -6.5/-4.6/-5.6/-7.0 | -6.5/-5.1/-5.3/-6.7 | -4.1/-3.7/-4.3/-5.9 |
| pages, 6 each | -6.1/-2.5/-1.1/-0.2 | -5.4/-2.5/-1.0/-0.3 | -2.6/-0.9/-0.1/-0.1 |

- Padding was 16.4% of contact bytes and 9.3% of page bytes. The gain falls short of that because padding bits are still sent: on strong signals the stream is mostly the packet's own bits, so known ones are nearly pure waste.
- Contacts: 5 of 212 cases give about half the gain, the median case gains nothing, and without the five it is 3.4%. One case got slower, 0.84 to 1.47 s, untraced.
- No failures or wrong reads. Not checked: false reads on empty band, whole-band runs, computing (roughly 4% more).
- Method: a prior on the message bits before the turbo decoder; the end of the text is scored from the soft bits and refreshed each round. Kept out of the size test.
- Reasoned, not tried: forcing a minimum of padding cannot pay, since a known bit still costs its airtime; padding in front gains nothing, since bits are shuffled before sending.

Claude recommends adopting the estimate and keeping 16 sizes; Rob asked for fuller measurement first.

refs: outside git: scratchpad padfec/padding.patch, report.md; worktree .claude/worktrees/agent-afd42aa28756af378 (on 66effc8); native/rx/src/recv.rs:attempt

<!-- dnote:entry 2026-12-28.00047928
timestamp: 2026-12-27T19:00:47-05:00
marker: finding
parent_commit: "66effc8"
headline: "31 packet sizes against 16: 7% less airtime on long messages at any level, none on short, 16-20% more decoding"
-->
## 2026-12-28.00047928 · [finding] · 31 packet sizes against 16: 7% less airtime on long messages at any level, none on short, 16-20% more decoding · 66effc8

Doubling the packet sizes from 16 to 31 saves about 7% of airtime on messages of 500 characters and more, at every signal level, and nothing on short ones. It costs 16-20% more decoding and changes the format.

Python simulator, same messages, recordings and seeds as the 16-size runs. Sizes added halfway between the old ones (10, 14, 20, 28, ... 1280).

| chars | padding, % of packet | airtime |
|---|---|---|
| 20 | 24 to 22 | -0.2% |
| 50 | 11 to 5 | -0.1% |
| 100 | 11 to 5 | -1.7% |
| 200 | 14 to 8 | -4.3% |
| 500 | 14 to 9 | -6.8% |
| 1,000 | 14 to 8 | -7.4% |
| 2,000 | 15 to 10 | -8.2% |

- Sweep overall -5.5% (se 1.0) on 704 messages; -5.2/-5.6/-5.7/-6.6% at -12/-6/0/6 dB. Practice contacts -2.8% (se 0.5) on 696.
- Lost 6 to 5 (sweep) and 5 to 4 (contacts); none wrong.
- Receiver: the size test's computing doubles, and the first full try is at a wrong size 301 times of 704 against 263. Computing times are rough, the machine was busy.
- Short messages gain nothing because the finder's half second sets their airtime.
- Not checked: simulated paths, false alarms on empty band, the Rust receiver.

refs: outside git: scratchpad sizes32/report.md; explore/talk.py:SIZES, hear

<!-- dnote:entry 2026-12-28.05901045
timestamp: 2026-12-27T20:38:21-05:00
marker: finding
parent_commit: "66effc8"
headline: "Padding estimate, full measurement: 4-5% less airtime in the live whole-band receiver, no wrong reads, 4 more signals read"
supersedes: ["2026-12-28.00047544"]
-->
## 2026-12-28.05901045 · [finding] · Padding estimate, full measurement: 4-5% less airtime in the live whole-band receiver, no wrong reads, 4 more signals read · 66effc8

The decoder's estimate of where padding starts, measured on fresh signals in the whole-band receiver: 4.2% less airtime overall, 5.4% when the start-of-try gate counts only unknown bits. No wrong reads, none lost. Replaces the first test's figures.

Whole-band, real padded text, each message compressed by itself: 58 recordings of 120 s at 48 kHz, 1,136 signals. Change in total seconds of signal [95%, resampling messages], better/same/worse:

| group | n | estimate | with the gate |
|---|---|---|---|
| contacts | 696 | -2.9 [-4.0,-1.8] 132/525/7 | -3.8 [-5.6,-2.4] |
| 100 chars | 160 | -1.2 [-1.9,-0.6] 32/123/0 | -1.2 |
| 200 | 160 | -4.0 [-6.4,-2.4] 63/93/1 | -5.7 |
| 500 | 120 | -9.0 [-12.0,-5.9] 65/49/2 | -10.7 |
| all | 1,136 | -4.2 [-5.4,-3.2] 292/790/10 | -5.4 [-6.7,-4.1] |

- By level, all groups: -5.6/-3.8/-2.4/-2.1% at -12/-6/0/6 dB.
- Place given (corpus --track, 1,312 signals): all -5.9 [-7.4,-4.5], with the gate -6.5; 1,000 chars -7.4, 2,000 -9.1, pages -5.4. By padding share: none +0.3, up to 10% -3.0, 10-20% -6.5, over 20% -11.3.
- Read 1,092 without and 1,096 with. No checksum fitted wrongly in about 150,000 looked at. 416 signals without padding: 395 read either way. 27 empty-band recordings: nothing read, but only 44 checksums looked at.
- Worst slowdowns whole-band: 2.21 to 3.26 s and 1.55 to 1.98 s; the rest 0.2 s or less.
- Reading CPU about 10% lower (93.5 to 83.7 s); rough, the machine was busy.

Outside git, may be lost: the test sets (scratchpad corpus2, wide2, empty), their scripts (corpus2_tools) and the full tables (padfinal/report.md).

refs: native/rx/src/pad.rs; _dnote_/references/native.md

<!-- dnote:entry 2026-12-28.05901463
timestamp: 2026-12-27T20:38:21-05:00
marker: finding
parent_commit: "66effc8"
headline: "Short messages gain little from the padding estimate live: most are read the moment the search is sure; the slow case was the give-up rule"
-->
## 2026-12-28.05901463 · [finding] · Short messages gain little from the padding estimate live: most are read the moment the search is sure; the slow case was the give-up rule · 66effc8

Why the padding estimate gains less on short messages in live use, and what the odd cases of the first test were.

- In the whole-band receiver 61% of contact messages are read within 0.05 s of the search being sure of them, so they cannot get faster. 100-character messages 69%, 200 13%, 500 none. The search is sure 1.78 s after a contact message starts on average (3.6 s at -12 dB, 0.75 s at 6 dB).
- The one slowed case (0.84 to 1.47 s) was the give-up rule, not the prior: a try reached 0.925 sureness, dipped to 0.806 and was dropped, and the size test then ranked the right size low. With giving up off it reads at 0.79 s.
- The big gainers are real: 25-31% padding in 24-96 byte blocks. Without the prior the receiver fails try after try, and is still 21-60% later with tries 1% apart.
- The gate that binds is the start of a full try (bits heard at least 0.75 of the block). Counting only the bits the prior does not supply is `--loose 4`. The other gates add nothing consistent.
- Never giving a try up (`--eager`) gives the estimate -8.3% on track contacts, against -1.2% without the prior, at more than twice the checksums looked at. So the give-up rule still costs something; no principled fix was found.
- Reading CPU per second of signal is about the same; totals fall because signals finish sooner.

refs: native/rx/src/recv.rs:attempt, first, need; native/rx/src/track.rs:advance; native/rx/src/pad.rs

<!-- dnote:entry 2026-12-28.05901853
timestamp: 2026-12-27T20:38:21-05:00
marker: decision
parent_commit: "66effc8"
headline: "Padding estimate adopted in the Rust receiver, on by default; packet sizes stay at 16"
-->
## 2026-12-28.05901853 · [decision] · Padding estimate adopted in the Rust receiver, on by default; packet sizes stay at 16 · 66effc8

The Rust receiver now estimates where a block's padding starts and treats the padding bits as known. It is on by default, with the start-of-try gate counting only unknown bits. Packet sizes stay at 16. Rob's decision, after the full measurement in 2026-12-28.05901045.

Why: about 4-5% less airtime in live use, most of it on weak signals and longer messages, with nothing changed on the air, no wrong reads and slightly less computing.

Rejected:
- 31 packet sizes: 7% on long messages only, a format change, 16-20% more decoding (2026-12-28.00047928).
- Forcing a minimum of padding: a known bit still costs its airtime, so it cannot pay. Reasoned, not tried.
- The fixed lean without an estimate: about two thirds of the gain on contacts, under half on pages, and 2% worse on blocks without padding.

Notes:
- `--pad off` gives the old behaviour, and `corpus --python` keeps it off. The told-the-end and check kinds stay in for measuring.
- The Python receiver is unchanged; the Rust one is now ahead of it here.
- Checked after adopting: all Rust tests; the default build equals the measured runs case by case on 121 signals, and `--pad off` equals the old program.

refs: native/rx/src/pad.rs; native/rx/src/recv.rs:attempt; _dnote_/references/native.md

<!-- dnote:entry 2026-12-28.08748631
timestamp: 2026-12-27T21:25:48-05:00
parent_commit: "9571613"
headline: "Operator's screen: planning notes and clickable mockup started; text-message feel with a Slack-style sidebar recommended"
-->
## 2026-12-28.08748631 · Operator's screen: planning notes and clickable mockup started; text-message feel with a Slack-style sidebar recommended · 9571613

The operator's software now has planning notes and a clickable mockup to react to. Recommendation, not yet confirmed by Rob: conversations feel like text messages, and only the sidebar is borrowed from Slack.

Why: texting fits what the radio does (a message arrives whole or not at all, each can get a real delivery tick, people take turns). Slack implies things HF cannot keep: always connected, typing indicators, editing, threads, synced history.

Started from Rob's paper sketch (not in the repo): sidebar of bulletins, channels, direct messages, mail and CQs; waterfall with the transmit window; three chats; a transmit Auto/Manual switch; a "Network response" checkbox; one shared message box. Changed from it: each panel has its own message box, because a shared one leaves doubt about which chat you are typing into.

The delivery tick rests on the protocol's "done", so it means the other radio decoded the message, never that a person read it. Rob likes the ticks.

The mockup is simulated throughout: no radio, modem or network. Only the seconds-on-air estimate uses measured figures (2026-12-28.00047143). Its 10 checks pass in headless Chrome as of 27 Dec 2026; Safari, Firefox, touch and screen readers are untried.

Rob asked for this work to stay apart from the modem and coding: notes in ux/, trial code in ux/scratch/.

refs: ux/notes.md (six open questions for Rob); ux/scratch/mockup.html; ux/scratch/check_mockup.py; entries 2026-12-27.50135812, 2026-12-26.77188434

<!-- dnote:entry 2026-12-28.08749053
timestamp: 2026-12-27T21:25:49-05:00
marker: decision
parent_commit: "9571613"
headline: "Operator's screen: one chat panel is active, and the left bar chooses what it shows"
-->
## 2026-12-28.08749053 · [decision] · Operator's screen: one chat panel is active, and the left bar chooses what it shows · 9571613

One chat panel is active at a time, and clicking a name in the left bar chooses what that panel shows. Rob's idea, after trying the first mockup.

Why: three panels felt like too much, and it was not obvious how to control any one of them. Rejected: the first version, where the software picked a panel when a name was clicked. The same conversation in two panels would be possible but not useful (Rob), so clicking a name already showing makes its panel active.

Details filled in by Claude and shown in the mockup, not separately confirmed: one to three panels, two to start; numbered and coloured panels, with the same mark in the sidebar and on the waterfall; the software never replaces a conversation in a panel (an answer to a CQ takes an empty panel or waits as unread); drafts are kept; fewer panels never drops the active one.

refs: ux/notes.md "One active panel"; ux/scratch/mockup.html:open, setFocus, setCount

<!-- dnote:entry 2026-12-28.08749459
timestamp: 2026-12-27T21:25:49-05:00
marker: decision
parent_commit: "9571613"
headline: "Transmitter control: software sends when ready, or messages queue on Hold; the program starts on Hold"
-->
## 2026-12-28.08749459 · [decision] · Transmitter control: software sends when ready, or messages queue on Hold; the program starts on Hold · 9571613

The operator has a prominent transmitter control with two states: the software transmits when it is ready (the normal case), or outgoing messages queue until the operator allows transmission. The program starts in the queueing state, called Hold. Both are Rob's decisions.

Why start on Hold: opening the program then never keys a radio, for example one with no antenna.

Form proposed by Claude, in the mockup: a switch with two labelled positions, On and Hold. Rejected: Rob's first thought of a "Transmit enabled" button, because one button leaves doubt whether its words give the state now or what a click will do. Hold is also the stop button (Esc); a message cut off goes back to the front of the queue. While held, the waiting items are listed and can be taken back, or sent as a batch before returning to Hold.

Consequence for the protocol: on Hold the radio cannot send "done" either. The other station carries on and ends with "No answer" although the text arrived. So no answer does not prove a message failed. The mockup drops old "done"s instead of queueing them, since nobody is still listening for them.

Rob's sketch had a "Transmit Auto / Manual" switch. Claude first misread it as who picks the frequency; it is this control.

refs: ux/notes.md "The transmitter switch"; ux/scratch/mockup.html:setHeld, sendThenHold, takeBack, transmitDone; entry 2026-12-27.50135812

<!-- dnote:entry 2026-12-28.08749858
timestamp: 2026-12-27T21:25:49-05:00
marker: decision
parent_commit: "9571613"
headline: "Mail is organized by recipient, with waiting messages marked; recipient setup comes later, elsewhere in the product"
-->
## 2026-12-28.08749858 · [decision] · Mail is organized by recipient, with waiting messages marked; recipient setup comes later, elsewhere in the product · 9571613

Mail is organized by recipient, one row per person in the left bar like the other groups, with waiting messages marked. Rob's decision.

Why: recipients will mostly have no callsign. The usual path is that the network delivers an email or a text message to them and they can reply, so each person is a conversation.

Recipients are configured elsewhere in the product. Rob asked for that setup not to be built yet.

Proposed by Claude, in the mockup: an outlined "2 waiting" for messages the network holds, a solid "2" for messages here and unread. The radio cannot know what is waiting until it asks, so the group shows when it last checked. Outgoing messages get two ticks: "The network has it" (a network station's "done"), then "Sent on as a text message", learned at the next check.

For whoever designs the setup:
- Keep phone numbers and addresses off the air; use a short number for each person.
- Replies go out in the clear, and the person replying may not know it, so the text or email should say so.
- Let only people who have been set up reach the operator, or spam costs airtime.
- Messages for people without licences come under third-party rules (47 CFR 97.115, 97.113). The notes state these from memory: check them first.
- Undecided: whether another ham's mail appears under Mail or in the Direct conversation (Claude suggests Direct), and whether long emails are listed before fetching.

refs: ux/notes.md "Mail is organized by person"; ux/scratch/mockup.html:checkMail, fetchMail

<!-- dnote:entry 2026-12-28.08750271
timestamp: 2026-12-27T21:25:50-05:00
parent_commit: "9571613"
headline: "What the operator's screen needs from the protocol: sender and recipient, message kind, CQ, early notice, mail lists"
-->
## 2026-12-28.08750271 · What the operator's screen needs from the protocol: sender and recipient, message kind, CQ, early notice, mail lists · 9571613

The planned screen needs several things the signal or protocol does not yet provide. Listed for the modem and coding work to weigh; none is agreed. Drawn from the log, not from reading the current code.

- Who sent it and who it is for, in every message. Without it a message cannot be filed into a chat, and station identification is required anyway.
- What kind of message it is: direct, CQ, channel and topic, bulletin or mail.
- A CQ of fixed length, since nobody can say "done" to it.
- An early "someone is sending here" event with the frequency. The Rust receiver notices strong short signals after 0.6-1.0 s, which is soon enough.
- A rule for two stations that start sending at once. The mockup holds a message while a signal is coming in, which makes this rarer but does not remove it.
- A sign that the two ends use a different model.bin or qso.txt, so the screen can say so instead of showing nonsense.
- For mail: a short number for each recipient, a list of who has messages waiting and how many, and what became of messages sent earlier.
- An estimate of how much more is needed, if the receiver can give one, for a progress display.

Estimated from log figures, not measured: from Enter to the delivery tick is about 3 s for 100 characters at -6 dB, if "done" is heard at the first pause.

refs: ux/notes.md "What this asks of the protocol"; entries 2026-12-27.75911895, 2026-12-27.79736847, 2026-12-27.53801431, 2026-12-28.00047143

<!-- dnote:entry 2026-12-28.11349172
timestamp: 2026-12-27T22:09:09-05:00
marker: finding
parent_commit: "531ee29"
headline: "How long to send before listening: aim for 85% success, about 1.6 times the predicted need; 95% costs 9% more time"
-->
## 2026-12-28.11349172 · [finding] · How long to send before listening: aim for 85% success, about 1.6 times the predicted need; 95% costs 9% more time · 531ee29

A lone sender does best sending enough to get through about 85% of the time, then listening. That is about 1.6 times the need predicted from message length and the last three replies. Covering 95% costs 9% more clock time than today's rule and 66% more sending.
Why: a few messages are far harder than the rest, so the last 5% are cheaper to catch with a second stretch.

Replay of 160 conversations of 14 messages, first message left out, 2.4 s pauses. Today's rule is exchange.py's timetable with the hint.

| aim | times the need | first time | keyups | sending, s | clock, s |
|---|---|---|---|---|---|
| today | - | 69% | 1.48 | 2.31 | 6.01 |
| 80% | 1.4 | 80% | 1.35 | 2.35 | 5.70 |
| 85% | 1.6 (between rows) | 85% | 1.25 | 2.55 | 5.66 |
| 90% | 1.9 | 90% | 1.17 | 2.93 | 5.83 |
| 95% | 2.7 | 95% | 1.08 | 3.84 | 6.53 |

At 80%, clock -5.1% [-6.9, -3.1] and keyups -9% against today; the 85% row has no error range. A reply telling SNR (3 dB steps, 1 dB error) works as well as one telling the signal needed; both together add nothing measurable.

Test set: 20 conversations, each at -9/-3/3/9 dB and with two kinds of drift; one link each, strength wandering 3.4 dB (sd), 2,240 signals read by the Rust receiver told where the signal is. "Done" assumed as strong as the message. Scripts were in the session's scratch folder and are not in git.
refs: explore/exchange.py:two, explore/stop.py:hint, explore/paths.py:SLOW, 2026-12-27.50136169

<!-- dnote:entry 2026-12-28.11349601
timestamp: 2026-12-27T22:09:09-05:00
parent_commit: "531ee29"
headline: "Ideas to try: SNR in the ack, full-power opening then power set every turn, CQ length by depth, relay delay"
-->
## 2026-12-28.11349601 · Ideas to try: SNR in the ack, full-power opening then power set every turn, CQ length by depth, relay delay · 531ee29

Ideas to try for acks, SNR reports and power, worked out with Rob on 2026-12-27. None is built or decided.

Rob's: open a contact at full power with a short call; trade SNRs in the first replies; then set power every turn, up or down within a cap. A CQ gets no ack, so the operator sets its length by how deep to dig, with a default like a voice CQ.

Claude's additions:
- "Done" already comes in 8 versions. Let them mean SNR in 3 dB steps, not a length hint: no extra airtime. In a text reply, 3-4 bits.
- Send SNR only, no duration (Rob suggested one): only the next sender knows how long its message is.
- Both directions need a report, since noise differs. The sender knows what power it used, so the ack need not say.
- Missed ack: back to full power at once. Turn down one step at a time. At full power and still weak: send longer.
- One operator setting from "save battery" to "be quick".
- Key the radio about 50 ms before sending and stop the signal before unkeying, adjustable, so amplifier relays never switch under power.

CQ length for 95% of CQ-sized messages (12-24 byte packets, simulated): 0 dB 1.5 s, -6 dB 2.5 s, -12 dB 4.5 s, -15 dB about 11 s (15 messages only). Suggested default 5 s, then listen and repeat; repeats also catch late tuners, as joining partway is not built.

Open: with several stations sending the same message, one "done" carries one SNR. Who tells the others?
refs: explore/stop.py:HINTS, explore/stop.py:pattern, native/tx/src/stop.rs, 2026-12-27.50135812, 2026-12-27.53801431, 2026-12-28.08750271

<!-- dnote:entry 2026-12-28.11355068
timestamp: 2026-12-27T22:09:15-05:00
marker: finding
parent_commit: "531ee29"
headline: "Longer or louder: radiated energy is least near -12 dB; counting the radio's own draw (guessed), aim to arrive at about -3 dB"
-->
## 2026-12-28.11355068 · [finding] · Longer or louder: radiated energy is least near -12 dB; counting the radio's own draw (guessed), aim to arrive at about -3 dB · 531ee29

Quieter and longer wins on radiated energy down to about -12 dB. Once the radio's own draw is counted, the best level to arrive at is about -3 dB, and it is a flat optimum.
Why: 3 dB more power pays only if it more than halves the sending time, which stops being true above about -12 dB.

| arrives at, dB | sending, s | radiated energy (0 dB = 1) |
|---|---|---|
| -15 | 7.96 | 0.22 |
| -12 | 3.67 | 0.20 |
| -9 | 2.42 | 0.26 |
| -6 | 1.83 | 0.40 |
| -3 | 1.33 | 0.58 |
| 0 | 1.16 | 1.0 |
| 3 | 0.98 | 1.7 |
| 9 | 0.83 | 5.7 |

Way to choose: minimize sending time x (power + the price of a second, in watts). Draw above listening GUESSED, not measured, as 45 + 23 sqrt(W) for a 100 W radio and 4 + 7.5 sqrt(W) for a 10 W portable. For a 100 W radio arriving at +9 dB: 229 J a message at full power, 137 J at 6 W arriving at -3 dB. If full power cannot reach -3 dB, full power was best.

Whole conversations were replayed only with older targets, for a station at +9 dB on full power: aiming for +3 dB or better saves 40% of radiated energy for 7% more clock time, 0 dB 65% for 15%. Aiming for -3 dB is not replayed. The table is sending time only, no pauses, power set exactly right.
Next: measure a real radio's current at several power levels. Same test set as the sending-length entry of this date; scripts not in git.
refs: 2026-12-26.77187759, explore/pauses.py

<!-- dnote:entry 2026-12-28.11947381
timestamp: 2026-12-27T22:19:07-05:00
marker: finding
parent_commit: "531ee29"
headline: "Weak-signal use: 10-16 s of signal is enough to read a short message near FT8's limit, but our search does not notice it"
-->
## 2026-12-28.11947381 · [finding] · Weak-signal use: 10-16 s of signal is enough to read a short message near FT8's limit, but our search does not notice it · 531ee29

If this is ever adapted for weak signals: just sending longer already gets a short message read near FT8's limit in 10-16 s, but the receiver does not notice signals that weak. The search needs the work, not the decoder.

One 12-byte packet, 11 recordings, measured paths, 3.4 dB slow fading. SNR in 3 kHz over the band median; FT8's 2.5 kHz scale reads about 0.8 dB higher. FT8's limit was taken as -21 on its own scale (-22 here) from the literature, not run.

| SNR, dB | half read by | 80% by | search noticed it |
|---|---|---|---|
| -15 | 3.2 s | 5 s | 10 of 11 |
| -18 | 4 s | 8 s | 10 of 11, half by 32 s |
| -20 | 8 s | 13 s | 5 of 11 |
| -22 | 10 s | 16 s | 2 of 11 |
| -24 | 40 s | 64 s (10 of 11 read) | 0 of 11 |

Reading times are for a decoder told the start, frequency and size. The search was allowed up to 128 s on the first look and 64 s on the second, against 8 s normally.
Why it misses: our known symbols are about 12% of the signal, in runs of 5 added by strength; FT8 uses 27% and the clock.

Ideas, untried: a longer known opening for a CQ or first call; in a contact, search only near the known frequency and time; a longer "done" (1 s is heard 88% at -15 dB).

Quick test: times in 26% steps, 5 of 16 recordings dropped for gaps, no drift of tuning or clock. A gap at the start of a recording first gave impossibly good results. Python decoder; script not in git.
refs: explore/find.py:WINDOWS, explore/find.py:confirm, explore/cpm.py:Cpm, 2026-12-26.75958877, 2026-12-26.77187419

<!-- dnote:entry 2026-12-28.13002499
timestamp: 2026-12-27T22:36:42-05:00
marker: finding
parent_commit: "0752fb2"
headline: "Phase through real radios looks sound in a smoke test; fading faster than about 2-4 Hz is what breaks it"
-->
## 2026-12-28.13002499 · [finding] · Phase through real radios looks sound in a smoke test; fading faster than about 2-4 Hz is what breaks it · 0752fb2

Reading phase should survive ordinary radios such as an IC-7300 at both ends; fast fading is what breaks it, somewhere between 2 and 4 Hz. First look only: one short and one long message per condition, nothing on the air.
Why it is believable: PSK31, PACTOR and VARA send phase through voice radios; our path library was measured from real signals; the receiver finds tuning and timing itself and has known symbols every 0.15 s.

Seconds of signal needed at -9 dB, Rust receiver told where the signal is:

| condition | 32 bytes | 256 bytes |
|---|---|---|
| measured path | 0.84 | 4.9 |
| sound-card clocks 100 or 300 ppm apart | same | same |
| tuning sliding 0.2 Hz/s | same | same |
| gain dipping 12 dB about once a second | same | 5.4 |
| 10 ms of audio lost at 1.2 s | read before the loss | 9.3 |
| two echoes 2 ms apart, fading 1 Hz | 3.3 | 4.9 |
| same, 2 Hz | 5.7 | 7.7 |
| same, 4 Hz | 13.1 | not read in 32 s |
| same, 8 Hz | not read in 16 s | not read in 32 s |

Measured paths fade at about 0.5 Hz (median), the worst link 1.4 Hz. Polar and flutter paths, 10 Hz and up, are out of reach.

Untested: clock mismatch on long sends (100 ppm slips a symbol every 37 s, sends run to 190 s, this covered about 5 s); opening symbols clipped while the radio keys up; any real radio. Operators must turn off noise reduction, blanker, notch and speech compression, with AGC slow or off.
Scripts were in the scratch folder, not in git.
refs: explore/cpm.py:Cpm, explore/talk.py:Road, 2026-12-26.63767809, 2026-12-27.75911895

<!-- dnote:entry 2026-12-28.75939039
timestamp: 2026-12-28T16:05:39-05:00
marker: finding
parent_commit: "195146a"
headline: "Glide shape: sech^2 is 3-4% narrower than our half-sine but reads 0.6% slower, so the half-sine stays"
-->
## 2026-12-28.75939039 · [finding] · Glide shape: sech^2 is 3-4% narrower than our half-sine but reads 0.6% slower, so the half-sine stays · 195146a

The half-sine glide stays. A sech^2 glide (steepness 1.5, so the phase follows a tanh) was built into Rust, tested against it and taken out: it is a little narrower but messages take slightly longer to read.
Why tried: at the same length and closest-pair separation it measured 430-437 Hz wide at -26 dB against 450.

Same messages, noise and paths, new against old:

| test | signals | sending time | unread |
|---|---|---|---|
| told where the signal is | 1,312 | +0.6% [+0.3, +0.9] | 1 > 2 |
| whole band, told nothing | 1,136 | +0.3% [-0.4, +0.9] | 38 > 41 |

No wrong reads either way. A neighbour 500 Hz away gets 1 dB less; at 1,000 Hz it leaks 8 dB more (-65 against -73) from the step where the sech^2 is cut off.

- The width could only pay by sending symbols about 3.5% faster, perhaps 3% net, and 30 samples a symbol is built into the receiver's rates. The present signal already leaves 50 Hz of the 500 unused.
- Smooth ends (raised cosine) over 2 symbols: 520 Hz, too wide. Over 3 symbols: 390 Hz but 4,096 histories to search, not 512.
- The glide's shape is set in three places. rx/src/search.rs:phase has its own copy, easy to miss.
- Not covered by any width figure: the signal switches on and off at full strength, which clicks. A fade of a few ms is not built.

Patch and test sets were in the scratch folder, not in git.
refs: explore/cpm.py:KINDS, native/tx/src/cpm.rs:pulse, native/rx/src/search.rs:phase, 2026-12-26.65552045, 2026-12-26.68398135

<!-- dnote:entry 2026-12-28.75939470
timestamp: 2026-12-28T16:05:39-05:00
marker: finding
parent_commit: "195146a"
headline: "Markers in our signal: only the known runs show when weak; the glide's symbol rhythm is there but far too faint"
-->
## 2026-12-28.75939470 · [finding] · Markers in our signal: only the known runs show when weak; the glide's symbol rhythm is there but far too faint · 195146a

The known runs are the only marker in our signal, the same whatever is sent, that is usable when weak. The modulation leaves others, but they are too faint.

| marker | size | time to stand 6 deviations clear, white noise |
|---|---|---|
| known runs, added by strength | 12.6% of symbols | under 8 s at -12 dB, about 20 s at -18, about 90 s at -22 |
| symbol rhythm: 266.67 Hz in the signal times a delayed copy | 2% | about 15 s at -6, over 2 minutes at -12, nothing in 128 s at -18 |
| tones at +-667 and +-933 Hz after the 8th power | 4% each | 8 s at +9, about 45 s at +3, nothing at -3 |

SNR in 3 kHz; the run search was told the frequency, not the time. Few trials each (3 or 4), no fading.
Why the rhythm is faint: each glide lasts two symbols, and overlapping half-sine glides add up to a steady average movement. A half-sine glide of one symbol gives 15%, at nearly twice the width (99% of power in 570 Hz against 311).

The runs are all sent at one absolute phase, so the signal would allow adding them in step for the whole transmission; the path's wandering phase prevents it.
Scripts were in the scratch folder, not in git.
refs: explore/find.py:score, explore/cpm.py:Cpm, 2026-12-28.11947381

<!-- dnote:entry 2026-12-28.79582974
timestamp: 2026-12-28T17:06:22-05:00
marker: finding
parent_commit: "1217670"
headline: "Glide shape, by calculation: carrying rate follows how evenly power fills the band; the half sine is within 0.3% of the best"
-->
## 2026-12-28.79582974 · [finding] · Glide shape, by calculation: carrying rate follows how evenly power fills the band; the half sine is within 0.3% of the best · 1217670

On weak signals the data rate this modem can carry depends almost only on how evenly its power fills the band: its effective width, (sum S)^2 / sum S^2 of the power spectrum, 212 Hz today. The two-symbol half-sine is within about 0.3% of the best two-symbol glide at its leakage. More rate comes only from shorter glides, which leak more.
Why asked: sech^2 read slower (2026-12-28.75939039), so would the opposite change gain? It does, but only by widening.

Calculated, not run on recordings: bits per symbol for equally likely symbols on a steady channel with known phase, by the forward sum over all 512 histories (Arnold-Loeliger). 15 shapes, 2 x 20,000 symbols, same data and noise for each, about 10 s. Es/N0 = SNR in 3 kHz + 10.5 dB.

| glide | 26 dB width | outside 500 Hz | eff. width | rate at -15 dB | at -10.5 dB |
|---|---|---|---|---|---|
| sech^2 1.5 | 418 | -36.0 dB | 210 | -0.2% | -0.4% |
| half sine, 2 symbols (now) | 434 | -35.0 | 212 | 0 | 0 |
| best found, same leak | 438 | -35.5 | 216 | +0.3% | +0.5% |
| half sine, 1.75 | 480 | -32.0 | 226 | +1.0% | +2.1% |
| raised cosine, 2 | 500 | -29.5 | 233 | +1.4% | +2.9% |
| half sine, 1.5 | 559 | -26.8 | 243 | +2.0% | +4.1% |

- It predicted sech^2 0.1-0.5% slower; the recordings measured 0.6%.
- Best found: search over 8 cosine terms; a half sine on a small pedestal.
- Rate today: 0.32, 0.43, 0.57, 0.93, 1.38 bits a symbol at -16.5, -15, -13.5, -10.5, -7.5 dB. The code tops out at 0.6, so gains above about -13 dB cannot be collected.
- A flat 500 Hz signal would carry about 12% more at -13.5 dB, by w log2(1 + x/w), not a run. That is another modulation.
- Widths here read today's signal as 434 Hz, the earlier entry 450: compare within the table only.

Scripts (sir.py, best.py) were in the scratch folder, not in git.
refs: explore/cpm.py:KINDS, 2026-12-28.75939039

<!-- dnote:entry 2026-12-28.79588225
timestamp: 2026-12-28T17:06:28-05:00
marker: decision
parent_commit: "1217670"
headline: "Glide shape is settled: keep the two-symbol half sine"
-->
## 2026-12-28.79588225 · [decision] · Glide shape is settled: keep the two-symbol half sine · 1217670

The glide stays as it is: a half sine over two symbols. The question of its shape is closed.
Why: a calculation over 15 shapes puts it within about 0.3% of the best two-symbol glide at the same leakage (2026-12-28.79582974), and the one trial on recordings, sech^2, read 0.6% slower.
Rejected: a half sine over 1.75 symbols. About 1% more rate on weak signals, but twice the power outside 500 Hz (-32 dB against -35), and above about -13 dB the code's fixed rate, not the signal, is the limit.
Reopen only with a different modulation or a different band width, not another shape.
refs: 2026-12-28.79582974, explore/cpm.py:KINDS, native/tx/src/cpm.rs:pulse, native/rx/src/search.rs:phase, 2026-12-28.75939039

<!-- dnote:entry 2026-12-28.82113976
timestamp: 2026-12-28T17:48:33-05:00
marker: decision
parent_commit: "804636f"
headline: "Power and length by flow: full power except in one-to-one contacts; calls to nobody in particular get an automatic length"
-->
## 2026-12-28.82113976 · [decision] · Power and length by flow: full power except in one-to-one contacts; calls to nobody in particular get an automatic length · 804636f

Rob's calls on 2026-12-28, sorting every flow by who must hear the transmission. Power is adjusted only in a one-to-one contact; everything else goes out at full power.

| who it is for | flows | power | length |
|---|---|---|---|
| nobody in particular | CQ, bulletin, first call | full | automatic: the longer of a minimum and what a decode at -10 or -12 dB takes |
| one known station | contact, mailbox | set from reported SNR | until "done" |
| any one of several | query to the network | full | until "done" |
| all of several | net, group | full | until "done" |

- No operator setting for length. This replaces "the operator sets CQ length by how deep to dig" in 2026-12-28.11349601.
- The SNR report: the 8 versions of "done" mean SNR in 3 dB steps; an answer to a CQ carries it as 3-4 bits, since a CQ gets no "done". Rob: "yes. i like it".
- Full power for several stations answers who tells the other senders their SNR: nobody. The network can still pick senders by how well each hears the query.

Why full power there: the off-grid side sends only short queries and "done", and the network stations are on mains.
Rejected: Claude's first table, with power set for the best station in the third row and the worst in the fourth.

Not fixed: the minimum, and -10 against -12 dB. A CQ-sized message, 95% of the time: 4.5 s at -12 dB (simulated), about 3.5-4 s at -10 by interpolation, so at that depth the minimum never applies.
Claude's ideas, not taken up: a "heard you, could not read you, send longer" reply; one remembered number per station (the SNR it would hear at full power); software turning down at most about 15 dB below the radio's own setting (a guess).
Nothing built; no new simulation.
refs: 2026-12-28.11349601, 2026-12-28.11349172, 2026-12-28.11355068, explore/stop.py:HINTS

<!-- dnote:entry 2026-12-28.82114440
timestamp: 2026-12-28T17:48:34-05:00
parent_commit: "804636f"
headline: "Packet schema proposed by Claude: plain-bit envelope plus three fountain fields; Rob not convinced, awaiting his critique"
-->
## 2026-12-28.82114440 · Packet schema proposed by Claude: plain-bit envelope plus three fountain fields; Rob not convinced, awaiting his critique · 804636f

Claude's proposal for what a packet carries, 2026-12-28. Rob: "not sure i agree with all these"; it waits for his critique. Nothing is decided or built.

Envelope at the start of every packet, in plain bits ahead of the compressed text:

| field | bits | meaning |
|---|---|---|
| kind | 4 | CQ, direct message, bulletin, query, fountain packet, spare values |
| from | 28 | sender's full callsign, so every packet identifies itself |
| to | 28 | recipient's full callsign; left out of CQs and bulletins |
| SNR heard | 4 | how well the sender last heard the recipient, 3 dB steps |
| message counter | 4 | tells a resend from a new identical message |
| compressor version | 4 | a mismatch is reported, not shown as nonsense |

In fountain packets only: message number (16), piece count (12, how many pieces the message was cut into), packet number (16, which mix of pieces; below the piece count = the plain pieces). Stations must not repeat each other's packet numbers. Names are Rob's and Claude's: "packet number" (Rob), "message counter" so it is not read as one.

Header: 44 bits for a CQ or bulletin, 72 for a direct message, 116 for a fountain packet. Size stays out (told by the signal); "done" unchanged.

Reasoning, none of it tested:
- Cost about 0.15 s on a short message at -6 dB, interpolated from 2026-12-28.00047143 (9 bytes 1.3 s, 31 bytes 1.6 s). In a contact the receiver could treat the expected envelope as known bits, as with padding.
- Pieces help only above roughly 1,000 characters (500-character pieces cost no airtime, 100-character ones about 50% more). A chat line gains from several senders only if their signals are combined: each sends a different part of the same endless code. That is a signal question, undesigned.
- A fountain packet would be the one exception to 2026-12-27.79736847.
refs: 2026-12-28.08750271, 2026-12-27.63480894, 2026-12-27.58837773, native/app/src/text.rs

<!-- dnote:entry 2026-12-29.03169594
timestamp: 2026-12-28T19:52:49-05:00
marker: finding
parent_commit: "804636f"
headline: "Scaled to 2.8 kHz: a 6x clock with longer echo reach beats six signals side by side at equal PEP; ceiling 3.8 kbit/s"
-->
## 2026-12-29.03169594 · [finding] · Scaled to 2.8 kHz: a 6x clock with longer echo reach beats six signals side by side at equal PEP; ceiling 3.8 kbit/s · 804636f

The 500 Hz mode fills the US HF limit (2.8 kHz by the 26 dB rule) best as one carrier with the clock 6x faster: 1,600 symbols/s, about 2.6-2.7 kHz wide, still constant power, with the receiver's echo reach stretched. At equal peak power it carries 15-50% more than six of today's signals side by side from 5 to 15 dB SNR and about 3x at 0 dB; they meet at 20 dB. Ceiling 3.8 kbit/s net (2.37 bits per symbol), reached near 15 dB.

Why: six added signals peak 7.1 dB (1 sample in 1,000) to 8.6 dB (worst) over their average. Clipping at 6 dB costs nothing measurable (own distortion 33 dB down, 26 dB width unchanged), so they run 6 dB down. Rejected: the 6x clock with today's receiver. Echoes land up to 3 symbols late, it reaches 2/3 of a symbol, and it stalls at 1.2-1.7 kbit/s. Tested fix: 23 delayed copies instead of 5, path points 0.9 s apart in modem time.

Net kbit/s at equal PEP, SNR in 3 kHz 0/5/10/15/20 dB:

| path | 6x, long reach | 6x, today's receiver | six side by side |
|---|---|---|---|
| steady | 1.4/2.4/3.3/3.8/3.8 | same | 0.46/1.2/2.2/3.1/3.8 |
| good | 0.63/1.2/1.8/2.8/3.5 | 0.67/1.3/2.0/2.7/3.0 | 0.23/0.81/1.6/2.3/3.0 |
| moderate | 0.42/1.0/2.4/3.2/3.6 | 0.38/0.85/1.4/1.6/1.7 | 0.19/0.86/1.7/2.5/3.2 |
| poor | 0.52/1.3/2.4/3.1/3.4 | 0.34/0.75/1.0/1.2/1.3 | 0.14/0.81/1.7/2.5/3.3 |

Method: Python modem unchanged, path stretched instead (delays x6, fading /6); two equal echoes 0.5 ms/0.1 Hz, 1 ms/0.5 Hz, 2 ms/1 Hz; 20 packets of 128 bytes a cell; each gives up after 16 s of modem time (2.7 s real), which cost the fast clock packets at -5 dB. Not tested: Rust, computing cost of the reach, real recordings (path library is 500 Hz only), one message coded across six carriers, other sizes, a radio.

refs: explore/cpm.py:TAPS,NEAR; explore/gmsk.py:KNOT,ALIKE; scripts in session scratch wide6/ (exp.py, exp2.py, papr.py), not in git; 47 CFR 97.307(f), FCC 23-93

<!-- dnote:entry 2026-12-29.03170018
timestamp: 2026-12-28T19:52:50-05:00
marker: finding
parent_commit: "804636f"
headline: "At equal PEP the 2.8 kHz mode carries 2-5x VARA HF 2750 up to 15 dB SNR; VARA passes it above 20 dB"
-->
## 2026-12-29.03170018 · [finding] · At equal PEP the 2.8 kHz mode carries 2-5x VARA HF 2750 up to 15 dB SNR; VARA passes it above 20 dB · 804636f

At equal peak power the 2.8 kHz version of our mode (6x clock, long echo reach) carries 2-5 times what VARA HF's 2750 Hz levels do up to 15 dB SNR. VARA draws level near 20 dB on a steady path and wins above: 7.1 kbit/s at 25 dB, where ours stops at 3.8.

Why: VARA's fast levels (11-17, 2.4 kbit/s and up, many carriers) have peaks 9.9-10.4 dB over average; ours has none. VARA peak over average by level 4-10: 0, 3.4, 4.5, 7.8, 8.5, 9.2, 9.2 dB. VARA's top frame rates: 8.5 kbit/s in 2750 Hz, 7.0 in 2300 Hz (bytes per frame over frame length, no ack time). PACTOR 4: 5.5 kbit/s uncompressed in 2.4 kHz (maker's figure, not simulated).

Net kbit/s, SNR in 3 kHz with the highest peak at that level, -5/0/5/10/15/20/25 dB (ours not run at 25):

| path | ours | VARA, best level in hindsight |
|---|---|---|
| steady | 0.59/1.4/2.4/3.3/3.8/3.8 | 0.12/0.30/0.43/1.1/2.4/4.7/7.1 |
| good | 0.24/0.63/1.2/1.8/2.8/3.5 | 0.08/0.18/0.26/0.43/0.92/2.0/3.1 |
| moderate | 0.04/0.42/1.0/2.4/3.2/3.6 | 0.10/0.16/0.36/0.49/1.1/2.4/4.4 |
| poor | 0.12/0.52/1.3/2.4/3.1/3.4 | 0.10/0.14/0.35/0.49/1.2/2.3/4.0 |

What tilts it: towards VARA, the level is picked with hindsight; towards ours, VARA is read by our own receiver (explore/vara.py, maybe weaker than the real program) and gets no clipping. Both are handed their place. 30 frames per level and cell for VARA, 20 packets for ours; same simulated two-echo paths as the scaling test. Our -5 dB moderate cell (2 of 20) is probably the 2.7 s give-up limit, not the modulation.

refs: explore/vara.py:modulate,decode,levels; scripts in session scratch wide6/ (vexp.py, final.py), not in git; scaling result in the entry just before this one

<!-- dnote:entry 2026-12-29.03472388
timestamp: 2026-12-28T19:57:52-05:00
marker: finding
parent_commit: "804636f"
headline: "Correction: 6x is 2.9-3.0 kHz, over the HF limit; a 5.5x clock fits, rates about 8% lower (ceiling 3.5 kbit/s), rankings unchanged"
supersedes: ["2026-12-29.03169594"]
-->
## 2026-12-29.03472388 · [finding] · Correction: 6x is 2.9-3.0 kHz, over the HF limit; a 5.5x clock fits, rates about 8% lower (ceiling 3.5 kbit/s), rankings unchanged · 804636f

Correction: the 6x clock does not fit the 2.8 kHz HF limit. Today's signal is 484-500 Hz wide by the 26 dB rule (explore/compare.py:shape's rule: 500 Hz on six real frames, 484 on random symbols), not the 450 Hz the 6x choice assumed, so 6x is 2.9-3.0 kHz. A 5.5x clock fits: 1,467 symbols/s, 2.75 kHz, ceiling 3.5 kbit/s. Six of today's signals side by side do not fit either; five do.

What is now true: every rate in the superseded entry, and the "ours" rates in the VARA comparison (2026-12-29.03170018), stands about 8% lower at a clock that fits (rate follows the clock; the SNR scale moves 0.4 dB). This is arithmetic, not a rerun: Rob chose not to rerun. The rankings hold: the fast clock with longer echo reach leads six (now five) side by side at equal PEP, today's receiver stalls on echoey paths, and both lead VARA up to 15 dB.

Unchanged and still measured: side-by-side peaks 7.1-8.6 dB over average, clipping at 6 dB free; the long reach (23 copies, path points 0.9 s apart in modem time) is what lets the fast clock through 1-2 ms echoes; net 2.37 bits per symbol at best.

Why it was missed: the width was taken from memory of an earlier calculation done by a different measure (434 and 450 Hz) instead of the test bed's rule. explore/wide.py now sets each band's clock from 500 Hz with 2.5% to spare and prints the check (`uv run explore/wide.py rules`).

refs: explore/wide.py:BANDS,rules; explore/compare.py:shape; explore/cpm.py docstring ("500 Hz wide by the 26 dB rule")

<!-- dnote:entry 2026-12-29.07357699
timestamp: 2026-12-28T21:02:37-05:00
marker: finding
parent_commit: "804636f"
headline: "On VHF/UHF the mode fits the limits at a 39x clock (2 m, 6 m: 24.7 kbit/s) and 195x (70 cm: 123 kbit/s); 70 cm smoke test only"
-->
## 2026-12-29.07357699 · [finding] · On VHF/UHF the mode fits the limits at a 39x clock (2 m, 6 m: 24.7 kbit/s) and 195x (70 cm: 123 kbit/s); 70 cm smoke test only · 804636f

The mode with a faster clock fits the US VHF/UHF limits on both width and symbol rate: x39 on 6 m and 2 m (10,400 symbols/s, 19.5 kHz, at best 24.7 kbit/s) and x195 on 1.25 m and 70 cm (52,000 symbols/s, 97.5 kHz, at best 123.3 kbit/s). Only a 2-packet smoke test on 70 cm has been run; the full grid in explore/wide.py is coded and not started.

Why: clocks are set from the 500 Hz width by the 26 dB rule with 2.5% to spare. The first choice (x44, x220) was over on width (21.3 and 106.6 kHz), and x220 was over the 56 kilobaud limit (58,667).

70 cm smoke, 28 Dec 2026, run at x220 before the fix: 2 packets per cell, white noise, 0.5 ppm tuning error, 32 packets, all read, no wrong answers. Net kbit/s at -113 / -103 dBm (noise figure 6 dB assumed), today's receiver, as run:
- steady 89.7 / 139.1
- town, parked 79.3 / 135.8
- town, driving 100 km/h 45.1 / 106.3
- hills, driving 100 km/h 90.6 / 122.2
At the legal x195 multiply by 0.886. That is arithmetic, not a rerun (Rob: do not rerun).

The receiver with longer echo reach (11 copies, path points x3.9 apart) matched today's within noise: echoes of 5 to 17 us sit inside one 19 us symbol, so what HF needed is not needed here.

Not shown, and the likely problems:
- Tuning: the +-6.5 Hz search allows 2.9 ppm on 70 cm and 1.7 ppm on 2 m, both stations together.
- Real-time decoding at 52,000 symbols/s: by rough arithmetic from logged Rust timings, 8 to 15 times too slow on one core for weak signals.
- Man-made noise: `--noise impulses` (clicks at 120 Hz, 25 dB over; a guess) is coded, not run.
- Paths are COST 207 cellular models (town, hills); no recordings exist above 30 MHz.
- Needs an I/Q transmitter, not an FM radio's audio port.

refs: explore/wide.py:BANDS,rules,fitted,one,fade; 2026-12-29.03472388 (the HF width correction); 47 CFR 97.307(f)

<!-- dnote:entry 2026-12-29.07358130
timestamp: 2026-12-28T21:02:38-05:00
marker: finding
parent_commit: "804636f"
headline: "Against VHF/UHF modes, on paper: about 2x NPR-70's US-legal rate on 70 cm, level with VARA FM wide on 2 m; none simulated"
-->
## 2026-12-29.07358130 · [finding] · Against VHF/UHF modes, on paper: about 2x NPR-70's US-legal rate on 70 cm, level with VARA FM wide on 2 m; none simulated · 804636f

On paper the VHF/UHF version of the mode would carry about twice the fastest US-legal ham mode on 70 cm and match VARA FM's top speed on 2 m, while reaching weaker signals. Nothing here was simulated for the other modes: these are their published top rates against our ceiling.

Why it is only on paper: no models of the other modes were built, and no sensitivity figures for them were found by search.

Top rates, kbit/s:
- 1200 baud packet (APRS): 1.2, any FM radio (from memory)
- 9600 baud packet (G3RUH): 9.6, FM radio with a data port (from memory)
- VARA FM narrow / wide: 12.75 / 25.21, FM channel; wide needs the data port (SEAPAC 2025 setup deck)
- NPR-70 modulation 20: 100 raw, 65 usable, in 100 kHz at 50,000 symbols/s; the only setting that looks legal on US 70 cm. Elsewhere up to 500
- Ours: 24.7 in 19.5 kHz (2 m, 6 m); 123.3 in 97.5 kHz (70 cm, 1.25 m)

What differs from the HF comparison: every mode in the list is constant power, so the peak-power edge over VARA HF does not carry over. Ours would gain by reading phase with a strong code whose rate adapts; plain FSK needs a strong signal and has one speed. Claude's estimate of that gain is 10 to 15 dB at the same bit rate, from how those receivers work, not measured.

Also from memory and not checked: D-STAR DD at 128 kbit/s on 23 cm only; WA4DSY 56 kilobaud modems.

Sources: seapac.org workshop deck "SEAPAC 2025 VARA FM SETUP"; hackaday.io/project/164092-npr-newpacket-radio and its NPR advanced guide v2.16.

refs: the VHF scaling entry just before this one; explore/wide.py:rules; 2026-12-29.03170018 (the HF comparison with VARA)

<!-- dnote:entry 2026-12-29.07918268
timestamp: 2026-12-28T21:11:58-05:00
marker: finding
parent_commit: "cf64337"
headline: "Python receiver caught up with Rust: same airtime on 58 of 58 signals, 3-10% less signal on contacts than before; older Python runs are no longer a baseline"
-->
## 2026-12-29.07918268 · [finding] · Python receiver caught up with Rust: same airtime on 58 of 58 signals, 3-10% less signal on contacts than before; older Python runs are no longer a baseline · cf64337

The Python receiver again decodes as the Rust one does: given place and size, the same airtime on all 58 corpus signals checked, no wrong answers. Three pieces were ported and are on by default: soft bits scaled by a self-check (honest), padding as known bits (padding), early give-up (thrifty). A fourth difference, not listed before, was ported too: how talk.py decides a full try is worth it (the bar on size sureness grows with block size; three candidate sizes, not two).

Why: experiments on the signal are easier in Python (tones, speed and pulse are settings there, constants in Rust), and an out-of-date baseline could pass off a gain Rust already has as a new one.

Seconds of signal needed, before / now / Rust (spot check, corpus of 236, place and size given):
- contacts -12 dB (18): 2.21 / 2.00 / 2.00
- contacts -6 dB (18): 1.06 / 0.98 / 0.98
- contacts 0 dB (18): 0.71 / 0.69 / 0.69
- pages -6 dB (4): 24.5 / 23.0 / 23.0

Gotchas:
- Runs from before this are not a baseline for new ones: the HF and 70 cm wideband figures (2026-12-29.03472388, .03170018, .07357699) used the old receiver. Rerun the baseline beside each new idea.
- Cpm(honest=0, thrifty=False, padding=False) is the old receiver; identical to the old code on 8 signals.
- `fountain corpus --python` still means the old way.

Still different: find.py (needs at least .5 s of signal; not compared with Rust's search), piecewise, the whole-band receiver. With size unknown 18 of 18 were read, but timings do not compare: Rust's --track skips the finding.

refs: explore/pad.py:Prior; explore/cpm.py:attempt,honesty; explore/gmsk.py:Code.halves; explore/talk.py:worth,hear; _dnote_/references/native.md; 2026-12-27.75733811, 2026-12-28.05901853

<!-- dnote:entry 2026-12-29.08727970
timestamp: 2026-12-28T21:25:27-05:00
marker: finding
parent_commit: "ac57716"
headline: "Going the long way round to avoid a reversal: no narrower, but about 2% more rate at the same legal width; not built"
-->
## 2026-12-29.08727970 · [finding] · Going the long way round to avoid a reversal: no narrower, but about 2% more rate at the same legal width; not built · ac57716

Going the long way round to avoid a reversal does not narrow the signal, but it carries about 2% more on weak signals at the same legal width. Not built; no decision taken.

The modem already takes the short way on every symbol: moves of 22.5 to 157.5 degrees either way. The only close alternative is 202.5 degrees onward in place of 157.5 back (150 Hz one way instead of 117 the other).
Why no narrowing: width follows how far the pitch goes from centre more than how sharply it turns (at constant power, RMS width equals RMS pitch offset exactly). A search over whole-turn choices for least power outside 500 Hz changed 1.7% of symbols and gained 0.2 dB.
Why more rate: power fills the band more evenly, as 2026-12-28.79582974 found for glide shapes.

Rule: carry on 202.5 degrees when the next move would be 157.5 back and the last move was A: 157.5 or more, B: 112.5 or more.

| | symbols changed | 26 dB width, density / total power | 99% | outside 500 Hz | eff. width | rate at -15 / -13.5 / -10.5 dB, clock slowed to equal density width |
|---|---|---|---|---|---|---|
| today | 0 | 496 / 383 Hz | 309 | -35.1 dB | 212 | 0 |
| A | 3.1% | 496 / 387 | 324 | -34.6 | 229 | +1.2 / +1.6 / +2.5% |
| B | 6.2% | 500 / 395 | 332 | -34.0 | 244 | +2.1 / +2.7 / +3.9% |

- B at equal total-power width: +1.8 / +2.2 / +3.1%; at equal 99% width: +1.1 / +1.3 / +1.6%. Rules that wrap more often do no better at equal width.
- 2% of rate is about 0.1 dB of signal.
- Calculated, not run on recordings: the method of 2026-12-28.79582974, whose rates it reproduces; 2 x 30,000 symbols, widths from 300,000, SNR in 3 kHz.
- The receiver would need the last tone in its search: 640 histories a symbol in place of 512, tables no longer keyed by phase alone, and the known runs' waveform changes.
Scripts were in the scratch folder, not in git.
refs: explore/cpm.py:wave, explore/cpm.py:table, explore/compare.py:shape, 2026-12-28.79582974, 2026-12-28.79588225

<!-- dnote:entry 2026-12-29.10198977
timestamp: 2026-12-28T21:49:58-05:00
marker: finding
parent_commit: "8ba39b8"
headline: "Read one bit at a time, our 8-phase signal gives a binary code only 73% of what it carries at -15 dB, and the receiver never passes that cap"
-->
## 2026-12-29.10198977 · [finding] · Read one bit at a time, our 8-phase signal gives a binary code only 73% of what it carries at -15 dB, and the receiver never passes that cap · 8ba39b8

On weak signals the largest loss between the Shannon limit and what we deliver is in turning 8 phases into 3 separate bits. A binary code that reads the bits one at a time, in one pass, can collect 73% of what the signal carries at -15 dB and 86% at -6. The receiver as built delivers 82-94% of that cap at every strength, so its loop between search and decoder is not recovering the rest.

Why: with Gray labels two bits say which half of the circle and survive noise; the third carries almost nothing until the other two are known (85% of the energy reads as bits, the textbook figure for 8 phases), and another 14% sits in how neighbouring symbols relate. Four phases map onto bit pairs exactly; eight cannot.

Useful bit/s, 128 bytes, white noise, steady channel, SNR in 3 kHz:

| SNR | Shannon, 500 Hz | signal carries | after known symbols | binary code, one pass | delivered |
|---|---|---|---|---|---|
| -15 dB | 125 | 114 | 100 | 73 | 60 |
| -12 | 232 | 196 | 171 | 129 | 116 |
| -9 | 406 | 306 | 267 | 213 | 200 |
| -6 | 663 | 427 | 373 | 322 | 300 |
| -3 | 1001 | 539 | 471 | 432 | 404 |

- Bits a data symbol at -15 dB: carries 0.429; one symbol at a time 0.370; one bit at a time 0.313; one bit with every other known 0.577; delivered 0.256.
- It explains why GMSK tied 8 tones at -15 to -9 dB (2026-12-26.67304580) under a ceiling 20-25% lower: one bit a symbol loses nothing this way.
- The signal is within 9% of Shannon at -15 dB, so arranging phase points differently has little left to give there.
- Untried: a code built to work with the search, or one whose symbols are phases, could collect the whole gap. Below about -13 dB the code only repeats, about 10% by theory, not measured.
How: forward and backward sums over all histories, 2 x 20,000 symbols, reproduces 2026-12-28.79582974; receiver run with padding off, 10 trials a strength. Scripts were in the scratch folder, not in git.
refs: explore/cpm.py:Cpm.bits, explore/cpm.py:search, explore/gmsk.py:Code, 2026-12-26.68398135

<!-- dnote:entry 2026-12-29.10206921
timestamp: 2026-12-28T21:50:06-05:00
marker: finding
parent_commit: "8ba39b8"
headline: "Give-up-early rule costs about 10% of airtime at -15 dB in white noise, and far more with 4 phases; thin evidence"
-->
## 2026-12-29.10206921 · [finding] · Give-up-early rule costs about 10% of airtime at -15 dB in white noise, and far more with 4 phases; thin evidence · 8ba39b8

In white noise at -15 dB the receiver's give-up-early rule (thrifty) drops tries that would have succeeded: a 128-byte message needed 17.6 s with the rule on and 15.9 s with it off. With 4 phases it misfires badly: 20.7 s on, 14.8 s off.

Why noted: found while comparing 4 phases with 8 (the entry logged after this one), where it reversed the result at -15 dB.

- Thin evidence: rule on is the mean of 10 trials, rule off the first 6 of the same seeds. Steady channel, no fading, padding off, Python receiver.
- Not checked at other strengths, other sizes or on recordings, where the rule was tuned.
- It is the rule, not the scaling of soft bits (honest): 4 phases with the rule on and scaling off 16.5 s; rule off and scaling off 15.2 s.
- The rule exists to save work; what turning it off costs in work was not measured.
Scripts were in the scratch folder, not in git.
refs: explore/cpm.py:Cpm.attempt, native/rx/src/recv.rs, 2026-12-29.10198977

<!-- dnote:entry 2026-12-29.10219047
timestamp: 2026-12-28T21:50:19-05:00
marker: finding
parent_commit: "8ba39b8"
headline: "4 phases at the same symbol rate and width: 6-14% less airtime from -6 to -12 dB, 5-16% more above -4 dB; thinning 8 to 4 mid-stream not run"
-->
## 2026-12-29.10219047 · [finding] · 4 phases at the same symbol rate and width: 6-14% less airtime from -6 to -12 dB, 5-16% more above -4 dB; thinning 8 to 4 mid-stream not run · 8ba39b8

With 4 phases in place of 8, at the same symbol rate and width, the receiver as built needs 6-14% less airtime from -6 to -12 dB and 5-16% more above about -4 dB. Idea, not run: send 8 phases first and 4 later, since whoever is still listening late in an endless transmission is weak.

Why it helps: 4 phases lose nothing when read as bits (2026-12-29.10198977). Calculated one-pass gain: 19, 17, 12, 5, -3% at -15, -12, -9, -6, -3 dB.

Airtime in seconds, 128 bytes, white noise, steady channel, 10 trials each:

| SNR | 8 phases | 4 phases | change |
|---|---|---|---|
| -12 dB | 9.04 | 7.80 | -14% |
| -9 | 5.23 | 4.77 | -9% |
| -6 | 3.49 | 3.29 | -6% |
| -3 | 2.59 | 2.73 | +5% |
| 0 | 2.10 | 2.43 | +16% |

- -15 dB: 15.87 against 14.84 s (-6%), give-up-early off, 6 trials; with it on 4 phases was slower (2026-12-29.10206921). -13.5 dB, rule on: 12.05 against 11.59 s.
- The weak end falls short of the calculation, probably because the code has no fresh bits left there and only repeats; untested.
- Width, density / total power / 99%: 8 phases 497 / 382 / 309 Hz; 4 phases 485 / 368 / 300; the even 4 of the 8 phases 495 / 369 / 299, centre 17 Hz low. The 4hs2 kind (333 symbols/s) is 606 Hz wide, so it is not the comparison.
- Thinning, estimated from the two pure runs: switching after 2.6 s (what -3 dB needs) costs strong signals nothing and saves about 1, 4, 10, 6% at -6, -9, -12, -15 dB. The third bit of later symbols becomes a check on the other two; shape, rate and width unchanged.
- Mirror image, from 2026-12-26.65552045 only: 16 phases in the first second, for strong signals.
How: a kind (4 tones, 30 samples a symbol, thinning 10, half sine over 2) added to KINDS in a scratch copy; no project file changed. Scripts were in the scratch folder, not in git.
refs: explore/cpm.py:KINDS, explore/cpm.py:Cpm, explore/compare.py:shape

<!-- dnote:entry 2026-12-29.50881197
timestamp: 2026-12-29T09:08:01-05:00
marker: finding
parent_commit: "3a3d735"
headline: "Shannon-limit trials: a 64-valued code on today's signal gives 18-34% more bit/s at -12 dB in simulation, nothing at 0 dB and up"
-->
## 2026-12-29.50881197 · [finding] · Shannon-limit trials: a 64-valued code on today's signal gives 18-34% more bit/s at -12 dB in simulation, nothing at 0 dB and up · 3a3d735

In simulation, a code over 64-valued symbols on today's signal, with a repaired receiver, delivers 18-34% more bit/s than the shipped modem at -12 dB. It reaches about 60% of the Shannon limit in white noise at -15 and -12 dB, where the shipped modem reaches 46 and 50%. At 0 dB and above nothing helped without giving up constant power.

Why: a night of trials (about 140 log entries) to find how near the limit the mode can get at 500 Hz and equal peak power.

Gain in bit/s over shipped, white / measured / moderate / disturbed, 128 bytes, seeds that chose nothing:

| | -12 dB | -6 dB | 0 dB | computing |
|---|---|---|---|---|
| receiver fixes only | +8 / +11 / +9 / +21% | +1 to +2% | 0 to +1% | 1.1-1.9x |
| and the 64-valued code | +19 / +26 / +18 / +34% | +1 / +7 / +4 / +9% | -1 to +2% | 1.2-3.9x |

- The code trades whole symbols with the search, so it avoids the loss from reading 8 phases as separate bits (2026-12-29.10198977). By itself it only ties the turbo code.
- It changes what is sent. Not checked for it: false reads on many trials, mistuning, unknown size, padding as known bits.
- These are simulations with place and size told; the receiver fixes gave far less on real recordings (entry on the Rust port).

refs: _dnote_/references/shannon-trials.md (every idea and result), _dnote_/references/shannon-diary.md (01:04, 03:10, 08:15); branch experiments/shannon-limit 9befb8c, limit/final/modem.py:final, limit/nonbin/nb.py

<!-- dnote:entry 2026-12-29.50890477
timestamp: 2026-12-29T09:08:10-05:00
marker: finding
parent_commit: "3a3d735"
headline: "Where the bits go on fading: from -6 dB up the 8-phase alphabet is the largest loss; at -12 dB alphabet, code and path share it"
-->
## 2026-12-29.50890477 · [finding] · Where the bits go on fading: from -6 dB up the 8-phase alphabet is the largest loss; at -12 dB alphabet, code and path share it · 3a3d735

On fading paths the largest loss from -6 dB up is the alphabet: 8 phases carry 79, 65 and 50% of the Shannon figure at -12, -6 and 0 dB even with a perfect code. At -12 dB three losses are about equal: the alphabet, the code and its loop, and not knowing the path.

Bit/s on our measured paths, 128 bytes, 24 paths a cell:

| | -12 dB | -6 dB | 0 dB |
|---|---|---|---|
| Shannon, averaged over the fading | 220 | 555 | 1102 |
| what 8 phases carry, perfect code | 173 | 359 | 550 |
| after known symbols (12.7%) | 153 | 303 | 467 |
| our receiver, told the true path | 113 | 256 | 412 |
| our receiver, shipped | 90 | 231 | 384 |

So a strong-signal gain needs a denser signal, not a better receiver. Echoes cost nothing beyond the fading itself. The peak-power limit costs under 10% below about -3 dB, so constant power is the right kind of signal there.

refs: _dnote_/references/shannon-trials.md, shannon-diary.md (22:21, 22:50, 23:17, 23:49); experiments/shannon-limit 9befb8c, limit/budget/

<!-- dnote:entry 2026-12-29.50890929
timestamp: 2026-12-29T09:08:10-05:00
marker: finding
parent_commit: "3a3d735"
headline: "Signal shapes: none of 346 constant-power ones beats our 8 phases enough to switch; 2 phases win only when weak, filtered ones only when strong"
-->
## 2026-12-29.50890929 · [finding] · Signal shapes: none of 346 constant-power ones beats our 8 phases enough to switch; 2 phases win only when weak, filtered ones only when strong · 3a3d735

No constant-power shape tried beats today's 8 phases by enough to switch. Of 346, the best carry 4-8% more at -15 to -9 dB, and only if the signal is read as a whole; longer glides that looked better on paper lost 0.4-1.9% in the receiver up to 0 dB.

What does win, only for part of the range (bit/s against today's signal, give-up rule off):

- 2 phases at 400 symbols/s: +13 to +18% at -12 dB, -8% at -6 dB in white noise. Turning from 8 to 2 phases after 4.5 s keeps 40-65% of that, but the weak signal is then harder to find, and it is pointless with the 64-valued code.
- 8 phases sent faster through a filter: +12 to +21% at +3 and +6 dB, -18% at -12 dB, peak 0.9 dB over the mean.
- 4 phases through that filter: +4 to +7% at 0 dB, -6% at -12 dB.
- 16 phases first: only from about +5 dB.
- Amplitude and phase together: 35-40% worse at -15 dB, +26 and +51% at +3 and +6 dB on paper, at equal peak power. Never built; the candidate for a separate strong-signal mode.

Gotcha: 2 phases with today's half-sine glide sit on the 26 dB line for width; the 3-symbol raised cosine is safely inside.

Fewer phases mid-stream, left untried in 2026-12-29.10219047, was tried with 2 phases; 4 phases between the 8 and the 2 added nothing.

refs: _dnote_/references/shannon-trials.md, shannon-diary.md (22:22, 22:34, 22:41, 22:42, 23:52, 00:24, 00:47, 01:34, 03:45); experiments/shannon-limit 9befb8c, limit/calc, limit/dense, limit/splice

<!-- dnote:entry 2026-12-29.50891377
timestamp: 2026-12-29T09:08:11-05:00
marker: finding
parent_commit: "3a3d735"
headline: "Thinner known symbols give 4% more rate but hide weak signals from the search; a 16 s search window finds far more of them"
-->
## 2026-12-29.50891377 · [finding] · Thinner known symbols give 4% more rate but hide weak signals from the search; a 16 s search window finds far more of them · 3a3d735

Thinner known symbols are not free: a run every 60 symbols instead of 40 gives about 4% more bit/s once a signal is found, but our search then misses most weak signals. Letting the search listen for 16 s instead of 8 finds far more weak signals with today's layout.

Found, of 40, explore/find.py, signals at random places in noise:

| | white -12 | white -15 | disturbed -12 | disturbed -15 |
|---|---|---|---|---|
| today, 8 s window | 40 | 23 | 27 | 5 |
| runs every 60 | 39 | 2 | 10 | 0 |
| today, 16 s window | 40 | 40 | 40 | 23 |

- Every signal found was read (10 a cell, down to -12 dB), so the loss is all in finding.
- An opening of 10 symbols instead of 20 is as easy to find, but worth only 0.4%.
- Runs every 80 cost up to 20% on the disturbed path; twice as many known symbols cost 6%.
- Not measured: false finds of a 16 s window on real bands (one false find here), its computing, and the Rust search.

Finding, not reading, limits short weak messages, as in 2026-12-28.11947381, so this is the lead worth following.

refs: _dnote_/references/shannon-trials.md, shannon-diary.md (03:10, 03:22, 03:50, 04:02); experiments/shannon-limit 9befb8c, limit/splice/blind.py; explore/find.py:WINDOWS

<!-- dnote:entry 2026-12-29.50891825
timestamp: 2026-12-29T09:08:11-05:00
marker: finding
parent_commit: "3a3d735"
headline: "Weak-signal decoding stalls because the path is fitted to the receiver's own guesses; a gentler loop saves 5-8% in simulation"
-->
## 2026-12-29.50891825 · [finding] · Weak-signal decoding stalls because the path is fitted to the receiver's own guesses; a gentler loop saves 5-8% in simulation · 3a3d735

On weak signals our decoding loop stalls because the receiver fits the path to its own guesses, and the fit then confirms them. The code is not at fault: told the true symbols for the fit, the same search and code need 14% less airtime at -12 dB in white noise.

The repair, for weak signals only: refine the path four more times before decoding, fit it only to what the decoder says of each symbol from elsewhere, feed back 80%, allow 20 passes. It saves 5-8% of airtime at -15 and -12 dB on every channel, but harms stronger signals, so it is switched by the first look (under 200 bit/s heard).

What is left: 14-24% of airtime at -12 dB on fading against a receiver given the true symbols. Up to half of that may be the unavoidable price of an unknown path. Three more rounds gained 0-2%:

- a 7-25% better first look buys 0.5-1.5%, because the loop learns the same things later;
- weighing beliefs by how sure the path is, or searching over a leftover path error: nothing;
- a try that fails is short of information from its first pass, so nothing late in the loop saves it.

refs: _dnote_/references/shannon-trials.md, shannon-diary.md (22:50, 23:45, 01:25, 02:46, 03:12, 03:23); experiments/shannon-limit 9befb8c, limit/iterate/fixed.py, limit/iterate/path.py

<!-- dnote:entry 2026-12-29.50892268
timestamp: 2026-12-29T09:08:12-05:00
marker: finding
parent_commit: "3a3d735"
headline: "Give-up rule confirmed to cost 10-12% of airtime in weak cells; judging by how much was heard gets most of it back"
supersedes: ["2026-12-29.10206921"]
-->
## 2026-12-29.50892268 · [finding] · Give-up rule confirmed to cost 10-12% of airtime in weak cells; judging by how much was heard gets most of it back · 3a3d735

The early give-up rule costs 10-12% of airtime in weak cells, now measured on 40 trials each: 17.65 against 15.89 s at -15 dB in white noise, and as much at -12 dB on the quiet and disturbed paths. It costs 2-3% elsewhere at -12 dB and about 1% at -6 dB. This replaces the thin evidence of the earlier entry.

Why it misfires: it wants 75% of the message heard at the first look, before the decoder has helped, while tries that succeed began as low as 52%.

A rule that judges by how much was heard (about 40, 80 and 90% of what is needed at passes 1, 3 and 5) gets most of it back for 1.1-1.3 times the work, against 1.3-1.9 times with no rule. Skipping a try or two after a hopeless one pays for part of that.

Gotchas:
- Compare any new receiver with the rule switched off, or the rule's own loss looks like the new idea's gain.
- The figures are for a known message size. With the size unknown the strict rule also throws out wrong sizes cheaply: on real recordings the new rule on every signal cost 1.5 times the reading work and gained almost nothing at -6 dB and above.

refs: _dnote_/references/shannon-trials.md, shannon-diary.md (22:22, 22:43, 22:46, 23:33, 00:20); experiments/shannon-limit 9befb8c, limit/code/rules.py; native/rx/src/recv.rs:attempt

<!-- dnote:entry 2026-12-29.50892716
timestamp: 2026-12-29T09:08:12-05:00
marker: finding
parent_commit: "3a3d735"
headline: "Code and decoder ideas that did not help: more states, third encoder, lower-rate parity, third-bit code, carried beliefs, damping"
-->
## 2026-12-29.50892716 · [finding] · Code and decoder ideas that did not help: more states, third encoder, lower-rate parity, third-bit code, carried beliefs, damping · 3a3d735

Tried on the code and decoder, and not worth trying again as they stand:

- **16-state encoders, or a third encoder:** both worse than today's turbo code.
- **New parity below rate 1/5 instead of repeats:** 5-6% for the code alone, but 1-2% at -15 dB in the receiver and no gain or a loss at -18 dB. The loop needs the repeats.
- **A separate small code for each symbol's third bit:** much slower, though that bit holds about 30% of the information.
- **Evenly spread parity, or repeating only message bits:** nothing, or a loss.
- **Carrying beliefs from one try to the next:** slower; the receiver locks into its own mistakes.
- **Damping the feedback at -6 dB, or other scalings of the soft bits:** nothing. Switching the scaling off costs up to 5.5%, so it must stay.
- **A try every 2.5% instead of 5%:** 1-1.5% less airtime for 1.6-2 times the work.
- **Codes over 256 to 1024 values:** 2-4% better alone at low rates, for several times the work.
- **Correcting the 64-valued code's over-sure beliefs:** they are 25-33% too sure, but only in tries that fail anyway.
- **Echo reach of 5 ms:** 2-3% on measured paths, nothing on the disturbed path.

refs: _dnote_/references/shannon-trials.md, shannon-diary.md (22:22, 22:33, 22:36, 22:43, 23:03, 23:14, 23:26, 00:40, 01:49, 03:46); experiments/shannon-limit 9befb8c, limit/code, limit/nonbin

<!-- dnote:entry 2026-12-29.50893164
timestamp: 2026-12-29T09:08:13-05:00
marker: finding
parent_commit: "3a3d735"
headline: "Weak-signal receiver fixes in Rust: only 3% less airtime at -12 dB on real recordings, for 1.4 times the reading work"
-->
## 2026-12-29.50893164 · [finding] · Weak-signal receiver fixes in Rust: only 3% less airtime at -12 dB on real recordings, for 1.4 times the reading work · 3a3d735

Ported to Rust, the weak-signal receiver fixes save only 3% of airtime at -12 dB on real recordings, for 1.4 times the reading work. Simulation had promised 7-8% for 128 bytes, and the port does give that on simulated signals, to within 0.01 s of the Python.

| -12 dB | old | new |
|---|---|---|
| simulated white, 128 bytes, 30 signals | 8.87 s | 8.25 s |
| simulated disturbed, 30 signals | 12.52 s, 28 read | 11.48 s, 30 read |
| recordings, size unknown, 217 signals | 8.06 s | 7.80 s |
| whole-band receiver, 260 signals | 4.85 s | 4.70 s |

- From -6 dB up airtime moves by about 1% or less. No wrong reads in 868 single and 1,136 whole-band signals.
- The whole 48 kHz receiver costs about a quarter more. Held to a Pi 4's or Zero 2 W's share of the Mac it read the same signals, but at 192 kHz on the Zero 2 W's share airtime rose from 4.53 to 4.70 s; at half that share it read 6 of 16 instead of 10. One run each; no real Pi.
- Why less than simulated is not established. Real messages are mostly shorter, and Rust already uses padding as known bits.

Lesson: check a receiver idea on the recordings with the size unknown before believing a simulated gain.

refs: branch experiments/weak-signal-receiver 64889f1, native/rx/src/recv.rs:attempt, switch `--weak off`; _dnote_/references/shannon-trials.md; 2026-12-27.77272622

<!-- dnote:entry 2026-12-29.50893616
timestamp: 2026-12-29T09:08:13-05:00
marker: decision
parent_commit: "3a3d735"
headline: "Nothing from the Shannon-limit trials is merged: too little gain for a small computer; the code stays on two branches"
-->
## 2026-12-29.50893616 · [decision] · Nothing from the Shannon-limit trials is merged: too little gain for a small computer; the code stays on two branches · 3a3d735

No code from the Shannon-limit trials goes into the main branch, neither the new modem nor the receiver fixes. Only the record of what was tried does. Today's 8-tone signal, turbo code and receiver stand.

Why: the target is modest hardware such as a Raspberry Pi (2026-12-25.72889845), and nothing earned its cost there.

- **64-valued code:** the largest gain, but on long, weak messages only. It changes what is sent, needs a second decoder, and takes 2-4 times the computing on stronger signals, where it gains nothing. To reconsider if long messages at -12 dB become a main use; that has to be settled before the on-air format is fixed.
- **Receiver fixes:** 3% less airtime at -12 dB on real recordings for 1.4 times the reading work. They change nothing on the air, so they can be added at any time.
- **2-phase turn, filtered opening, thinner known symbols:** each buys one strength at the cost of another, or of finding the signal.

The code stays on two branches, local only on 2026-12-29, so deleting them loses it: experiments/shannon-limit (9befb8c, Python trials) and experiments/weak-signal-receiver (64889f1, Rust, one commit).

refs: _dnote_/references/shannon-trials.md, _dnote_/references/shannon-diary.md

<!-- dnote:entry 2026-12-29.53794607
timestamp: 2026-12-29T09:56:34-05:00
parent_commit: "3492110"
headline: "A step-by-step page now explains how our signal is sent and read, with the real receiver played back"
-->
## 2026-12-29.53794607 · A step-by-step page now explains how our signal is sent and read, with the real receiver played back · 3492110

There is now a step-by-step page on how our signal carries and reads a message: 18 steps, one idea each. Sending is steps 1-10 (phase, end points, glides, overlap, width); reading is 11-18 (noise, known symbols, the 512 curves, chaining, reader and decoder in turns, listening on).

Why: Rob asked for it after finding the overlapping glides hard to follow from text and a still chart. It is modeled on the Questions mode of Rob's class page on the solenoid and transformer (southern_em2 project), at Rob's request. It differs in that each step states and explains its idea, where the class page asks first and leaves the answer to the picture.

What is real and what is drawn:
- Steps 12, 16 and 17 play back the Python receiver, recorded: one 128-byte message (seed 5), simulated noise, one path from our measured library. At -6 dB it was read at 3.9 s, with 210, 149, 107, 32, 0 message bits wrong after passes 1 to 5. It is one run, picked as a clear example, not a measurement.
- Steps 11, 14 and 15 compute live in the page, with the path known and no echoes. The page's own reader agreed with cpm.search to 1e-7 on a 10-symbol check (script not in git).
- The carrier is slowed to 2.5 cycles a symbol so that it can be seen.

Gotcha: record.py carries a copy of Cpm.attempt with notes taken, so a change to the receiver's loop has to be made there too before recording again.

refs: explain/modulation/index.html:STEPS, explain/modulation/record.py, .dviz/glide_overlap.py, commit 3492110

<!-- dnote:entry 2026-12-29.53795071
timestamp: 2026-12-29T09:56:35-05:00
marker: finding
parent_commit: "3492110"
headline: "Hard phase jumps at our speed would be 22-42 kHz wide by the 26 dB rule, not 3; one-symbol glides 875 Hz, ours under 500"
-->
## 2026-12-29.53795071 · [finding] · Hard phase jumps at our speed would be 22-42 kHz wide by the 26 dB rule, not 3; one-symbol glides 875 Hz, ours under 500 · 3492110

Keyed with hard phase jumps at our 266.67 symbols/s, 8-phase PSK is 22 kHz wide by the total-power reading of the 26 dB rule and 42 kHz by the density reading. The glide is what makes the signal legal; its power is constant either way.

| phase change | 26 dB width, density | 99% of power |
|---|---|---|
| jump | 42.4 kHz (21.6 by total power) | not measured |
| glide within one symbol | 875 Hz | 562 Hz |
| ours, glide over two symbols | 484 Hz | 312 Hz |

Gotcha: "26 dB below the peak" gives 3.0 kHz for the jump, and is not the rule. The rule compares what is outside with the mean inside the band, and that mean falls as the band widens. A jump's spectrum falls off so slowly that the two are 7 to 14 times apart. Claude first quoted the 3 kHz figure to Rob as if it were by the rule, and corrected it.

How: the jump from the exact spectrum of a square pulse; the glides from 60,000 random symbols, measured as compare.py:shape does. Our figure was 496-497 Hz in earlier entries; the difference is in how each was estimated.

refs: explain/modulation/record.py, explore/compare.py:shape, ground rule "signal width", 2026-12-29.08727970, 2026-12-28.75939470

<!-- dnote:entry 2026-12-29.53795529
timestamp: 2026-12-29T09:56:35-05:00
marker: finding
parent_commit: "3492110"
headline: "Even without noise, the phase at one instant fits four of the eight end points; only the curve tells them apart"
-->
## 2026-12-29.53795529 · [finding] · Even without noise, the phase at one instant fits four of the eight end points; only the curve tells them apart · 3492110

At the instant a glide lands, the phase fits four of the eight possible end points, even with no noise and a perfectly known path. Only the route through that instant tells them apart, so our signal can't be read by looking at one moment per symbol, as plain PSK can.

Why: the next glide is half done by then and has pulled the phase by half its move, +-11.25, 33.75, 56.25 or 78.75 degrees. The 8 end points times 8 pulls make 64 cases but land on only 16 spots, four cases each. Example: 78.75 degrees is 22.5, 67.5, 112.5 or 157.5 with a different glide following.

What following the curve gives, as the share of symbols whose likeliest phase is right:

| SNR | from the symbol's own glide | chained along the signal |
|---|---|---|
| -12 dB | 33% | 33% |
| -6 | 50% | 55% |
| 0 | 70% | 79% |
| 9 | 95% | 100% |

- Chaining helps strong signals most and does nothing at -12 dB. The rest has to come from the code.
- Path known, white noise, no echoes, no help from the decoder; 1,500 random symbols, so about +-2 points.

refs: explain/modulation/index.html:reader, explain/modulation/index.html:scores, explore/cpm.py:search, 2026-12-29.10198977

<!-- dnote:entry 2026-12-29.61365838
timestamp: 2026-12-29T12:02:45-05:00
marker: finding
parent_commit: "3320bc3"
headline: "Front filter costs 0.005 dB and three samples a symbol lose nothing; no gain from more samples or a matched front filter"
-->
## 2026-12-29.61365838 · [finding] · Front filter costs 0.005 dB and three samples a symbol lose nothing; no gain from more samples or a matched front filter · 3320bc3

The receiver's front filter and its three samples a symbol leave nothing to gain. The filter (241 taps on the 8 kHz audio, then every 10th sample kept) keeps 99.89% of the signal's power, and reading the filtered signal against unfiltered candidate curves costs 0.005 dB.

Why asked: would more samples a symbol, or a filter matched to the glide shapes, read better in noise? Neither can. 800 samples a second span 800 Hz and the signal is under 500 Hz wide, so samples in between can be computed from those kept, noise included; and comparing against the 512 curves already is a bank of matched filters.

Measured 2026-12-29 on 20,000 random symbols:

| from centre | filter | signal power beyond |
|---|---|---|
| +-230 Hz | -0.03 dB | -31.9 dB |
| +-250 | -0.6 | -34.5 |
| +-285 | -6.0 | -37.1 |
| +-340 | -51 | -40.2 |
| +-400 | -75 | -43.8 |

- It is tight around the signal, so a station in the 250-400 Hz skirt is already kept out.
- Noise passed: 543.6 Hz in all, against 800 samples a second. Neighbouring noise samples are alike (0.39 one apart, -0.20 two apart); what that does to the reader is the next entry.
- Two samples a symbol would span 533 Hz and clip the skirts. Not run.

The script (front.py) was in the scratch folder, not in git.
refs: explore/cpm.py:Cpm.front, explore/cpm.py:table, native/rx/src/told.rs, native/rx/src/dsp.rs:firwin

<!-- dnote:entry 2026-12-29.61377468
timestamp: 2026-12-29T12:02:57-05:00
marker: finding
parent_commit: "3320bc3"
headline: "Reader is 1.47x too sure because its noise samples are alike; fixing it saves 2-4% airtime at -12 dB only, and costs 1-4% above -6 dB with today's give-up rules"
-->
## 2026-12-29.61377468 · [finding] · Reader is 1.47x too sure because its noise samples are alike; fixing it saves 2-4% airtime at -12 dB only, and costs 1-4% above -6 dB with today's give-up rules · 3320bc3

The reader counts each of its 800 samples a second as a fresh look, but the front filter passes only 544 Hz of noise (2026-12-29.61365838), so it overstates its evidence 800/544 = 1.47x. Dividing the search's weight by 1.47 saves 2-4% of airtime at -12 dB and nothing from -9 dB up. Dropped into today's receiver it also costs 1-4% from -6 to 0 dB; with the give-up rules off that loss is gone, so it comes from thresholds tuned to today's numbers. Not adopted.

Why the gain is small: the honesty self-check (2026-12-27.75733811) already scales the soft bits the decoder sees. Its scale is 0.64-0.77 today and 0.91-0.99 with the correction, which confirms the 1.47. What is left is the weighing inside the chain.

Airtime against today's reader, same audio (negative is less):

| dB | rules on, steady | rules on, measured | rules off, steady | rules off, measured |
|---|---|---|---|---|
| -12 | -3.8% +-0.6 | -3.2% +-0.5 | -3.0% +-0.6 | -2.3% +-0.6 |
| -9 | -0.7 +-0.4 | -1.0 +-1.3 | | |
| -6 | +1.4 +-0.4 | +1.6 +-0.8 | +0.2 +-0.4 | -0.2 +-0.6 |
| -3 | +0.7 +-0.4 | +3.1 +-1.1 | | |
| 0 | +0.1 +-0.3 | +4.0 +-1.5 | -0.3 +-0.4 | +1.6 +-1.3 |

- More sure (0.68x): +31 to +39% at -12 dB. Less sure by 2.2x: +30 to +65% from -9 dB up with the rules on; that is the give-up rules, not the reading.
- 1.2x gets about two thirds of the gain at -12 dB (rules off).

Method: white noise at 8 kHz, 128 bytes, Python receiver, seeds 100-159 with the rules on and 100-129 with them off; +- is one standard error of the mean log ratio. Not run: real recordings, the same correction in the path fit, retuned give-up thresholds.

Scripts (sure.py, tally.py) were in the scratch folder, not in git.
refs: explore/cpm.py:Cpm.listen, explore/cpm.py:Cpm.attempt, explore/cpm.py:search, 2026-12-29.61365838, 2026-12-27.75733811

<!-- dnote:entry 2026-12-29.62495821
timestamp: 2026-12-29T12:21:35-05:00
marker: decision
parent_commit: "3320bc3"
headline: "Sidecar for commenting on HTML pages: the server adds the comment layer, comments are an append-only log beside the page, pages follow a three-level contract"
-->
## 2026-12-29.62495821 · [decision] · Sidecar for commenting on HTML pages: the server adds the comment layer, comments are an append-only log beside the page, pages follow a three-level contract · 3320bc3

We now have a sidecar for commenting on local HTML pages: a small server serves the page and adds a right-click comment layer to it; comments are kept in an append-only `log.jsonl` beside the page with the full view the person had; an agent reads, replays, answers or edits, and marks each one. Built to be lifted out of this project into a Claude skill later.

Why: Rob wanted to point at a thing in a page and type, both to ask for changes and to ask about the topic, instead of describing in the terminal where the thing is.

The choices that shape it:
- The server injects the comment layer, so any page works unchanged and the server knows the file and its version. Turned down: the page calling a helper itself.
- Flat files, rows only ever added; a status is the latest status line. Turned down: a database, and editing rows.
- A copy of the page per version commented on, plus the saved state, lets the exact view be drawn again. Turned down: stored screenshots.
- A page may offer nothing (level 0), its whole state as one saveable object (level 1), and a description of what is under the pointer (level 2). A canvas page needs all three.
- This machine only, a fresh token per run, own-origin checks: any website in the browser could otherwise plant comments an agent would act on.
- The store ignores itself in git; the repository is public.

Checked in headless Chrome and then in real use in Chrome. Not checked: Safari, Firefox. Not committed when this was written.

The full record, the working flow, the gaps and what a skill would need are in the reference.
refs: _dnote_/references/sidecar.md, sidecar/CONTRACT.md, sidecar/sidecar.py, sidecar/client.js, explain/modulation/index.html:pageContext

<!-- dnote:entry 2026-12-29.62507306
timestamp: 2026-12-29T12:21:47-05:00
parent_commit: "3320bc3"
headline: "Sidecar's first use: three comments on the walkthrough read, replayed, acted on and resolved; the panel now lists comments in page order"
-->
## 2026-12-29.62507306 · Sidecar's first use: three comments on the walkthrough read, replayed, acted on and resolved; the panel now lists comments in page order · 3320bc3

The sidecar's first real use worked end to end: Rob left three comments on the walkthrough, the agent read each with its view, replayed it as a picture, acted, replied in the thread and marked it, and Rob resolved all three in the page. His verdict: the flow worked great.

What was done for each (2026-12-29):

| Comment | What the agent did |
|---|---|
| Step 1: after moving the phase the animation never runs again | Play/Pause added to step 1; Play lets go of a dragged hand, which swings back without a jump |
| Step 2: is differing by one bit good, bad or neutral? | Answered: good, and it costs no separation; cited 2026-12-29.10198977 |
| Step 3: A, B, C aren't clear | Named in the caption; both graphs labelled in the button colours |

What it taught:
- Looking at the replay picture before deciding was worth it every time.
- The panel listed comments newest first and Rob read that as scrambled. It now lists them in the page's own order (a page may give a step number as `order`), then oldest first.
- The edits to a page go in one write, so the open page reloads once; each edit was checked in a headless browser (no errors, all 23 steps still fit 1366x768).
- Rob's follow-up questions were about storage: plain text, everything in `log.jsonl`, rows only ever added. A skill should say so up front.

The walkthrough is now 23 steps (2026-12-29.53794607 says 18) and carries the hooks the sidecar reads.
refs: _dnote_/references/sidecar.md, 2026-12-29.62495821, explain/modulation/index.html:pageContext, explain/modulation/index.html:stopped, sidecar/client.js:place

<!-- dnote:entry 2026-12-29.77403374
timestamp: 2026-12-29T16:30:03-05:00
marker: finding
parent_commit: "4e9ebe5"
headline: "Evidence divided by 1.47 plus a self-check that can scale up: 3-4% less airtime at -12 dB in white noise, 2% on real recordings, no cost above (size given)"
-->
## 2026-12-29.77403374 · [finding] · Evidence divided by 1.47 plus a self-check that can scale up: 3-4% less airtime at -12 dB in white noise, 2% on real recordings, no cost above (size given) · 4e9ebe5

Dividing the search's evidence by 1.47 and letting the self-check scale soft bits up as well as down (cap 1.5, was 1) keeps the -12 dB gain and removes the cost above -6 dB that the correction alone had. Size and place given, 128-byte messages.

Why: after the correction the bits sometimes claim too little, and a self-check that could only scale down could not put that back. Rejected: loosening the give-up thresholds instead (same airtime, 2-26% more computing); correcting only the noise term of the weight (same result, less simple).

Airtime against the receiver before, -12/-9/-6/-3/0 dB, white noise, 60 seeds, steady | measured path:
- correction + cap 1.5: -3.75/-0.40/+0.33/+0.33/-0.65 | -3.20/-1.45/0.00/+0.16/+0.49 %, computing x0.94-1.00
- cap 1.5 alone: 0.00 everywhere
- correction, cap 1, give-up thresholds x0.9: -3.98/-0.97/-0.49/-0.16/-0.33 | -3.74/-2.09/+0.25/+1.72/+2.30 %

Real recordings (29, 174 frames per strength, measured path): -2.08+-0.74, -1.36+-0.77, +0.14+-0.55, +0.81+-0.53, +1.33+-0.64 %. Frames read 92.0 against 89.7% at -12 dB, 97.1 against 96.0% at -9. No wrong reads.

Gotcha: every one of these runs gave the receiver the block size. They missed what the change does when it has to work the size out, which is how it runs on the air (see the finding logged next). A receiver change needs `fountain corpus DIR --track --whole` or talk.hear as well as the size-given test.

refs: 2026-12-29.61377468 (the correction alone); explore/cpm.py:Cpm.listen,attempt; explore/compare.py --own. The test harness was scratch and is not kept.

<!-- dnote:entry 2026-12-29.77424432
timestamp: 2026-12-29T16:30:24-05:00
marker: finding
parent_commit: "4e9ebe5"
headline: "Size unknown: the 1.47 correction alone cost 12-20% on pages; the bits-heard bars and the first look's path fit assumed the old bit scale"
-->
## 2026-12-29.77424432 · [finding] · Size unknown: the 1.47 correction alone cost 12-20% on pages; the bits-heard bars and the first look's path fit assumed the old bit scale · 4e9ebe5

With the size not given, the corrected receiver at first needed 12-20% more airtime on page-length messages at -6 dB and up, and 3-6% more on contacts at 0 and +6 dB. Two parts of the receiver had been tuned to first-look bits that claimed 1.47 times more:
- talk.worth's bars on bits heard (.7 small blocks, .88 large) held full tries back: a 1024-byte page readable at 25.4 s was first tried at 28.0 s.
- begin's path refinement believes the search's phases to the power .5; with flatter phases the path fit got worse on strong signals (1-2% airtime, size given or not).
Dividing the bars by 1.47 and multiplying the exponent by 1.47 puts both right.

Why this way: feeding the size test bits scaled back up, with the old bars, was worse (contacts at -12 dB 1.97 s against 1.92; pages at -6 dB 26.40 against 26.11). Scaling the "heard three times over" bar (3) cost 2.5% at -12 dB; the wait rule's .8 x .7 made no difference. Both left alone.

Tuning recordings, Rust, size unknown, seconds of signal, contacts -12/-6/0/+6 dB | pages:
- before: 2.07 1.08 0.72 0.59 | 59.93 26.06 16.40 13.32
- correction and cap only: 1.92 1.08 0.80 0.64 | 61.16 30.03 18.90 14.33
- bars divided by 1.47: 1.92 1.07 0.75 0.60 | 59.91 26.11 16.40 13.32
- exponent .735 as well: 1.92 1.06 0.73 0.59 | 58.96 26.11 16.40 13.32

Exponent alone, size given, 1% steps, contacts against before: .5: -2.2/+0.9/+2.0/+1.2 %; .74: -2.0/-0.6/+0.4/-0.2; 1.0: -2.7/-0.8/-0.1/+0.7.

refs: 2026-12-29.77403374; explore/talk.py:worth,hear; explore/cpm.py:Cpm.begin; native/rx/src/recv.rs:worth,begin; native/rx/src/track.rs:advance; explore/lists/tuning.txt

<!-- dnote:entry 2026-12-29.77425132
timestamp: 2026-12-29T16:30:25-05:00
marker: decision
parent_commit: "4e9ebe5"
headline: "Adopted in Python and Rust: evidence divided by 1.47, self-check up to 1.5, bars and first-look exponent to match; 3-4% less airtime at -12 dB, x1.09 reading work"
-->
## 2026-12-29.77425132 · [decision] · Adopted in Python and Rust: evidence divided by 1.47, self-check up to 1.5, bars and first-look exponent to match; 3-4% less airtime at -12 dB, x1.09 reading work · 4e9ebe5

Both receivers now count the search's evidence for 1.47 times less (neighbouring samples share noise), let the self-check scale soft bits up to 1.5 times, and have the bits-heard bars and the first look's path exponent adjusted to match. Settings: cpm.Cpm(shared=1.47, top=1.5), Receiver.shared and .top in Rust. shared=1, top=1 is the receiver as it was; `fountain corpus --python` sets shared to 1.

Why: 3-4% less airtime at -12 dB with nothing lost at other strengths. Rejected: leaving the receiver alone; the two constants on their own (see 2026-12-29.77424432).

Scoring recordings (not used to set anything), 236 signals, Rust before against after, all read, none wrong:
- size unknown, 5% steps, contacts -12/-6/0/+6 dB: -4.2/-0.3/-1.0/+0.2 %; pages: -1.7/+0.9/+0.9/-1.0 % (6 pages a strength, one try is 5%)
- size unknown, 1% steps: contacts -3.7/-0.6/+0.1/+0.5 %; pages -2.4/-0.4/-0.4 %, and -9% at +6 dB from one page
- size given, 5% steps: contacts -2.0/-1.6/-1.0/+0.4 %
- computing over the corpus: size given 36.5 to 37.3 s, size unknown 46.6 to 50.6 s (x1.09)

Python and Rust: same airtime on 207 of 236 signals (209 before), the rest one try apart either way, averages equal in every row. Python, size unknown, before to after: contacts -3.4/-0.7/-0.1/0.0 %, pages -0.8/+0.9/+0.8/+0.8 %. cargo test passes.

Not checked: `fountain rx` on whole-band files; piecewise. Runs from before this are not a baseline at -12 dB: rerun the baseline beside each new idea.

refs: 2026-12-29.77403374, 2026-12-29.77424432, 2026-12-29.61377468, 2026-12-29.61365838; explore/cpm.py:Cpm.listen,begin,attempt; explore/talk.py:worth; native/rx/src/recv.rs; _dnote_/references/native.md; explore/lists/scoring.txt

<!-- dnote:entry 2026-12-29.81304660
timestamp: 2026-12-29T17:35:04-05:00
marker: decision
parent_commit: "056b2ed"
headline: "dexplain skill replaces the sidecar: records in _dexplain_/, pages tied by an id line, outline before any HTML, stepped pages in the walkthrough's look"
supersedes: ["2026-12-29.62495821"]
-->
## 2026-12-29.81304660 · [decision] · dexplain skill replaces the sidecar: records in _dexplain_/, pages tied by an id line, outline before any HTML, stepped pages in the walkthrough's look · 056b2ed

The sidecar is now a skill, `dexplain`, at `.claude/skills/dexplain/`. It does two jobs: it makes stepped explanation pages from a starter page, and it runs right-click comments on any HTML page. Its records moved from beside each page to one folder at the project root, `_dexplain_/<page-id>/`.

Why: Rob wants to ask for an explanation in any project and have one skill manage it. The skill lives here for now; he will move it, and meanwhile symlink it into other projects.

Rob's choices (2026-12-29):
- A page is tied to its folder by an id line in its head (`<meta name="dexplain-id">`), so rename and move need nothing. Turned down: mapping by file name or path, which breaks on rename.
- Outline first: a numbered list of steps he approves before any HTML.
- Stepped walkthrough by default, in the modem walkthrough's look. Free play with a Questions mode only on request.
- He says when to read comments. Turned down: a Send button, and acting on each comment at once.
- No brief file per page: the step list is the outline, the log is the history.
- `_dexplain_/` is committed, comments included, though this repository is public. Only the server's files and replay pictures are ignored. He may change his mind.
- The folder is `_dexplain_`, to match `_dnote_`.

New since the sidecar: a `page` line in the log says where the page is; one server per project on the first free port from 8778, started by `open`; a `check` command that visits every step in a headless browser; `steps` and `goTo` in the page contract.

Still open from the sidecar's list: editing and deleting comments; pages that load other files.

refs: .claude/skills/dexplain/SKILL.md, .claude/skills/dexplain/references/contract.md, .claude/skills/dexplain/references/page-shape.md, .claude/skills/dexplain/scripts/dexplain.py:resolve, _dnote_/references/sidecar.md

<!-- dnote:entry 2026-12-29.81326032
timestamp: 2026-12-29T17:35:26-05:00
marker: finding
parent_commit: "056b2ed"
headline: "dexplain trial: fresh agents built a 12-step page and handled two comments from the skill alone; looking at step pictures found eight faults the check passed"
-->
## 2026-12-29.81326032 · [finding] · dexplain trial: fresh agents built a 12-step page and handled two comments from the skill alone; looking at step pictures found eight faults the check passed · 056b2ed

Two fresh agents, given only the skill, did its two jobs on scratch projects (2026-12-29). One built a 12-step page on a retry rule from the starter page, in the right look, with a clean check. The other read two seeded comments, replayed them, made one change, answered one question with numbers it verified, and left resolving to the user.

What it showed, and what was changed:
- Looking at the step pictures matters more than the check. The building agent found eight faults `check` had passed: a bar through its neighbours, labels over dots, a caption untrue of its picture, overprinted digits.
- `check` looked 1.5 s after a step opens, with controls as they open, so a slow build and a slider's ends went unseen. Added: `--at`, `--state`, `--step`, `--scale`, and a default place for pictures.
- The shape notes described three things the starter page lacked: `{Step name}` in captions, a step that sets state when it opens, the closing recap step. All three are now in the starter.
- A control left over from another step can make a headline false. Steps now carry `set`.
- Added to the notes: length limits (a headline about 60 characters, a caption about 300, at 1366 wide); a pointer from the comment steps to the look rules; that `check` only reads, so a draft copy is safe.

Not done: no fresh trial after these fixes, no run without the skill for comparison, no tuning of the trigger description.

Cost: about 170k tokens and 13 minutes for the build; 80k and 2.5 minutes for the comments.

Raised by the agents and not taken: a command to evaluate an expression in the page (to check a number); panel and control columns in the outline; keeping step pictures inside `_dexplain_/`.

refs: .claude/skills/dexplain/scripts/dexplain.py:check, .claude/skills/dexplain/assets/template.html, .claude/skills/dexplain/references/page-shape.md, 2026-12-29.81304660

<!-- dnote:entry 2026-12-29.81326502
timestamp: 2026-12-29T17:35:26-05:00
parent_commit: "056b2ed"
headline: "Modem walkthrough moved under dexplain as modulation-c6aa: its three comments copied in, sidecar/ and the old .comments left in place"
-->
## 2026-12-29.81326502 · Modem walkthrough moved under dexplain as modulation-c6aa: its three comments copied in, sidecar/ and the old .comments left in place · 056b2ed

The modem walkthrough is now a dexplain page with id `modulation-c6aa`. Its three resolved comments and the saved page copy were copied into `_dexplain_/modulation-c6aa/`, and `check` passes on all 23 steps.

Changed in the page: three lines, the id line in the head and `steps` and `goTo` in `window.pageContext`.

Left in place, at Rob's choice: `sidecar/` and `explain/modulation/.comments/`. The old folder is ignored by git, so the copy in `_dexplain_/` is the one git will keep. Both go when he says.

Worth knowing:
- The old comments' `page` field is an object and the new ones' is a path. The reader uses neither.
- The sidecar's server from the morning still held port 8778 (process 1344, left running), so this project's dexplain server came up on 8780. `dexplain.py pages` prints the current address.
- If `explain/modulation/record.py` ever rewrites the page without its id line, `open` recognizes the page by its path and puts the line back.

Not committed when this was written.

refs: explain/modulation/index.html:pageContext, _dexplain_/modulation-c6aa/log.jsonl, 2026-12-29.62507306, 2026-12-29.81304660

<!-- dnote:entry 2026-12-29.82590659
timestamp: 2026-12-29T17:56:30-05:00
parent_commit: "1f985f9"
headline: "Options for a dexplain page to wake the terminal session: background wait command, session inbox by claude -p, or its raw socket; none built"
-->
## 2026-12-29.82590659 · Options for a dexplain page to wake the terminal session: background wait command, session inbox by claude -p, or its raw socket; none built · 1f985f9

A comment made in a dexplain page can wake the terminal Claude Code session, so a page could be built slide by slide with Rob reacting in the page. Nothing was built or tested; Rob chose to try the interactive build first with the skill as it is, telling the agent in chat to read new comments. These are the options if that proves too slow.

Page to session, three ways to ring the bell:

| Way | Delay | Cost | Risk |
|---|---|---|---|
| Background wait: a new `D wait` that exits when a comment lands; the agent runs it in the background and is re-invoked when it exits | about none | none | about 20 new lines; if it is not running, comments queue as they do now |
| Session inbox via `claude -p '...' --allowedTools "SendMessage,ListAgents"` run by the server | seconds | one model call a message | arrives marked as from another session, which the agent weighs as information, not as Rob's instruction |
| Session inbox by writing to its Unix socket (`/status`, Peer address) | about none | none | message format undocumented |

Claude recommended the background wait. Either way the bell should carry no words: it says a comment arrived and the agent reads it from log.jsonl, which only the project's own pages can write to.

Session to page already works: the page polls the server, reloads when its file changes and shows replies. Missing is a chat box not tied to a right-click, for messages that point at nothing.

Checked 2026-12-29 on Claude Code 2.1.358: the session has a name and lists peer sessions, so the inbox exists. Sending into it from a script was not tried. The inbox claims (2.1.224 or later, `crossSessionInbound`) come from a chat answer Rob pasted, not from the docs.

refs: .claude/skills/dexplain/scripts/dexplain.py:serve (the poll and event routes), .claude/skills/dexplain/scripts/client.js, 2026-12-29.81304660

<!-- dnote:entry 2026-12-29.83210185
timestamp: 2026-12-29T18:06:50-05:00
marker: decision
parent_commit: "1f985f9"
headline: "dexplain builds a page block by block: short foundation check, first step, then one step per \"next\", from a private tree the reader's reactions revise"
supersedes: ["2026-12-29.81304660"]
-->
## 2026-12-29.83210185 · [decision] · dexplain builds a page block by block: short foundation check, first step, then one step per "next", from a private tree the reader's reactions revise · 1f985f9

dexplain now builds a page one block at a time instead of from an approved outline. The agent reads the context for what the reader already knows, asks at most three questions in one message (often none), builds the lowest block as a single step, and on each "next" reads the page's comments, revises its tree and builds one more step. The rest of 2026-12-29.81304660 stands: records in _dexplain_/, the id line, the look, check, comments.

Why: this is Rob's own way of explaining. A lecturer builds a tree of knowledge in the student's head, every concept resting on ones they know or were just given, and the foundation has to be found with almost no questioning or people get annoyed. Rejected: showing the tree, or an outline with a "rests on" column, for approval (Rob wants it to feel like a person, the tree under the hood); and a tree fixed up front (it is discovered by interacting).

What the files do not say:
- Claude's choices, not yet confirmed by use: "next" also means "read my comments"; the outline-first route is kept for a whole-page build or a reader who is not in the session.
- When the reader lacks something a step leaned on, the fill-in step goes before that step and the reader is told to press Back.
- The tree is kept per page in _dexplain_/<page-id>/blocks.md, for the agent only.
- Documents only. The template and script are unchanged, so the newest step's Next button reads "Start over". Not yet tried on a real page.

refs: .claude/skills/dexplain/SKILL.md ("Making a page"), .claude/skills/dexplain/references/building-blocks.md, .claude/skills/dexplain/references/page-shape.md, 2026-12-29.82590659

<!-- dnote:entry 2026-12-29.85111836
timestamp: 2026-12-29T18:38:31-05:00
marker: finding
parent_commit: "362a0b7"
headline: "Prompting on how to explain made dexplain's pages worse than the first walkthrough, written with no skill; both trial pages thrown away"
-->
## 2026-12-29.85111836 · [finding] · Prompting on how to explain made dexplain's pages worse than the first walkthrough, written with no skill; both trial pages thrown away · 362a0b7

Guidance on how to explain made the explanation pages worse. On 2026-12-29 the dexplain skill, with its building-blocks method, was tried on a new page about our signal; Rob judged the result "way worse" than the first walkthrough (explain/modulation/), which was written in one go with no skill at all.

What was tried, in order, all the same evening:
- One step per "next" from a private tree of what the reader knows: three rounds left one usable step. Rob: "way too slow", "not happy with this flow".
- Iterating a text outline in chat, then slide descriptions, then building five slides at once: quicker, but the page was still thin and Rob threw it away.

Why it was worse (Claude's reading after comparing the two pages; Rob agreed the explaining guidance was the cause):
- The old page follows the real thing: three named symbols carried through 23 steps in fixed colours, with the modem's numbers. The new one drifted to general ideas (two tones, an FT8 comparison).
- "One claim to a step" and "start from what the reader knows" made each slide carry one small idea, where the old page puts a dial, a curve and a spectrum together.
- Claude rebuilt the story each time Rob reacted, so nobody held the whole.
- The rules sat in two places: references/building-blocks.md and, mixed in with styling, references/page-shape.md.

Not tested: a fresh agent with the stripped skill. The two trial pages (explain/signal/) and their records were deleted and are not in git.

Measured on the way, from explore/cpm.py:wave on 60,000 random symbols, 26 dB down by power density: 434 Hz with our glide, 619 Hz with the pitch stepped once a symbol (381 and 582 by total power).

refs: 2026-12-29.83210185, 2026-12-29.81326032, explain/modulation/index.html, signal width

<!-- dnote:entry 2026-12-29.85112326
timestamp: 2026-12-29T18:38:32-05:00
marker: decision
parent_commit: "362a0b7"
headline: "dexplain stripped to comments and styling: no guidance on how to explain, no interview, outline or step-per-next flow"
supersedes: ["2026-12-29.83210185"]
-->
## 2026-12-29.85112326 · [decision] · dexplain stripped to comments and styling: no guidance on how to explain, no interview, outline or step-per-next flow · 362a0b7

dexplain no longer says anything about how to explain. It keeps the comment machinery and the styling; which ideas, in what order, how many to a step and in what words are left to the agent's judgment, and SKILL.md says so. The block-by-block flow of 2026-12-29.83210185 and the outline-first step before it are both gone.

Why: the trial in the finding logged beside this entry. Rob's call: he likes the sidecar as a skill that works on any page and the prompting on how a page is styled; the explaining prompts were the harm. Rejected: going back to sidecar/ as it was at b88cf42, which would lose `check`, the id line and the fixes below.

Removed: references/building-blocks.md; the interview, the outline and its format, one step per "next"; from page-shape.md: one claim to a step, write for a newcomer, every step rests on earlier ones, build then combine, ask then reveal.

Kept from the trial:
- A comment on a step that was later removed: the panel now says the step is gone and leaves the page where it is. Before, it jumped to step 1 and marked the wrong thing. The session side (show, replay, reply) already worked from the saved copy.
- SKILL.md warns that the template's own steps are not a model.

Left in: the template's sample still has an ask-then-reveal pair. Rob's way of explaining stays on record in 2026-12-29.83210185, out of the instructions.

Rob also said dnote is the canonical memory for this project, not Claude's own memory files; not yet a ground rule.

refs: .claude/skills/dexplain/SKILL.md ("Making a page"), .claude/skills/dexplain/references/page-shape.md, .claude/skills/dexplain/scripts/client.js:gone, .claude/skills/dexplain/references/contract.md

<!-- dnote:entry 2026-12-30.01472431
timestamp: 2026-12-29T19:24:32-05:00
marker: decision
parent_commit: "0df39d1"
headline: "Explanation page explain/journey: channel first with the code as a black box, then the code; they meet at listening again"
-->
## 2026-12-30.01472431 · [decision] · Explanation page explain/journey: channel first with the code as a black box, then the code; they meet at listening again · 0df39d1

A second explanation page, explain/journey/, follows one real message from text to text in 25 steps. Its order is Rob's: overview, then the channel with the code as a box that says "not yet" or "done", then the code, then the one place they meet (listening again).

Why: the first draft went text, coding, modulation, demodulation, and Rob found the coding came too early and too dense. Rejected: that order, and the encoder wiring diagram and 5 x 280 cell grid that went with it. The turbo code is now a crossword with Across and Down solvers.

What Rob's comments asked for, useful for any later page:
- say WHY each thing is done, in the caption
- introduce a term before using it (the glide)
- simple pictures; busy ones lose him
- a question in a comment is often a request to change the page

State: 10 comments handled; 3 open from 19:20-19:22 on 2026-12-29 (steps One glide, Glide, Known symbols: he wants waveform time series there).

The page is built from a real run (k3fef 40 m recording, -9 dB, seed 7, measured path); record.py rewrites its DATA line and nothing else. index.html is edited by hand.

The size-dependent scramble (2026-12-27.63480894, never put to Rob then) has now been explained to him; he resolved that comment without objecting, which is not a recorded decision. The reason the page's replies gave for the per-symbol scramble (Cpm.flip) is Claude's inference; no reason is recorded.

refs: explain/journey/index.html:STEPS, explain/journey/record.py:pack, explore/talk.py:hear, _dexplain_/journey-140e/log.jsonl, 2026-12-29.53794607

<!-- dnote:entry 2026-12-30.01472946
timestamp: 2026-12-29T19:24:32-05:00
marker: finding
parent_commit: "0df39d1"
headline: "In one traced run listening again read few more symbols (113 to 129 of 217) but took 32 wrong bits to none"
-->
## 2026-12-30.01472946 · [finding] · In one traced run listening again read few more symbols (113 to 129 of 217) but took 32 wrong bits to none · 0df39d1

In one traced run, listening again improved the symbol readings only a little, yet took the message from 32 wrong bits to none.

| listen | likeliest phase right, of 217 | coded bits leaning wrong, of 651 | message bits wrong after its three decoder rounds, of 280 |
|---|---|---|---|
| 1 | 113 | 120 | 29, 26, 32 |
| 2 | 126 | 110 | 20, 13, 12 |
| 3 | 129 | 102 | 3, 0, 0 |

- Decoder rounds alone went nowhere on the first listen.
- Earlier tries on less signal ended at 16 to 43 wrong bits; the receiver's own estimate of what it had heard rose from 60% of need at 0.50 s to 98% at 1.00 s, where the check passed.
- One run only: 88 characters, 31 bytes in a 32-byte block, -9 dB, a measured path, 40 m noise. Chosen from eight seeds because it makes a clear example, so not typical.
- The readings leave out what the decoder already believed of the same symbol, so the gain comes from the path fit and the neighbours.

Rerun: uv run explain/journey/record.py "explore/recordings/k3fef_7060000_2026-12-25T19:57:10.554Z.wav" --snr -9 --seed 7 (about 4 s).

refs: explain/journey/record.py:run, explore/cpm.py:Cpm.attempt, explore/cpm.py:Cpm.listen

<!-- dnote:entry 2026-12-30.01473442
timestamp: 2026-12-29T19:24:33-05:00
marker: decision
parent_commit: "0df39d1"
headline: "dexplain shows steps by name: labels, panel order and replies follow a step when it moves"
-->
## 2026-12-30.01473442 · [decision] · dexplain shows steps by name: labels, panel order and replies follow a step when it moves · 0df39d1

dexplain now finds a comment's step by its name and works out the number when it shows it. An agent's reply names a step in braces, {Crossword}, and the panel shows its number at that moment.

Why: the journey page was reordered with ten comments on it. None was lost, comments on moved steps opened the right one, and replay still drew the deleted steps. But labels, panel order and replies kept the old step numbers. Rejected: rewriting the log, which is only ever added to.

- Comments on deleted steps come last, without a number. `list` and `show` give the name only, since they can't see the live page.
- `reply` prints a note when the text has a bare step number.
- Not covered: replies already written, and the first walkthrough's three comments, whose page keeps its step under `short` instead of `step`.

Seen and not fixed: the click mark returns to the same spot although other words may be there now; clicking a comment on a deleted step changes nothing in the page, and the panel doesn't offer the saved picture.

Checked on a copy, by moving a step and reading the panel again.

refs: .claude/skills/dexplain/scripts/client.js:renumber,named,place; .claude/skills/dexplain/scripts/dexplain.py:where,reply; .claude/skills/dexplain/references/contract.md; 2026-12-29.85112326

<!-- dnote:entry 2026-12-30.02194203
timestamp: 2026-12-29T19:36:34-05:00
marker: decision
parent_commit: "8f22e18"
headline: "The journey page now explains sending and receiving the first walkthrough's way, one idea a step along time; the code part is unchanged"
supersedes: ["2026-12-30.01472431"]
-->
## 2026-12-30.02194203 · [decision] · The journey page now explains sending and receiving the first walkthrough's way, one idea a step along time; the code part is unchanged · 8f22e18

The journey page (explain/journey/) now teaches sending and receiving the way the first walkthrough (explain/modulation/) did, in 37 steps instead of 25. The order Rob chose stays: channel first with the code as a box, then the code, then where they meet.

Why: Rob liked how the first walkthrough explained modulation, the glides, the missed end points and the corrections, and asked for that to be worked in, with reorganization if needed. The journey page had squeezed modulation into two steps, and he found the overlap of the glides buried there. Replaced: its frequency and phase plots, the number grid of known symbols, the eight-curves step and the bar chart of leanings.

What seems to work for him, beyond the list in the entry this replaces: one idea a step, drawn against time; the same three symbols A, B and C carried through every sending step; waveforms rather than tables.

What is real and what is not:
- The path, pass and known-symbol steps are our recorded run. record.py now keeps the path fit of every listen and no longer writes z and w.
- Noise, 512 curves, Every route and Lean use the first ten data symbols of that message but noise made in the page.
- Spectra and the Tries chart are the first walkthrough's recordings, on the page's MORE line, which record.py does not write.

Corrected: the page had set jumps at 42 kHz against our 484 Hz, two different readings of the 26 dB rule (2026-12-29.53795071). On the same reading jumps are 21.6 kHz; it now says over 20 kHz.

The three comments open in the earlier entry are answered and marked changed; Rob has not resolved them yet.

refs: explain/journey/index.html:STEPS, explain/journey/record.py:pack, explain/modulation/index.html, _dexplain_/journey-140e/log.jsonl

<!-- dnote:entry 2026-12-30.02194717
timestamp: 2026-12-29T19:36:34-05:00
marker: finding
parent_commit: "8f22e18"
headline: "In the traced run the path fit was off by 30%, then 14%, then 13% of the signal over three listens"
-->
## 2026-12-30.02194717 · [finding] · In the traced run the path fit was off by 30%, then 14%, then 13% of the signal over three listens · 8f22e18

In the traced run, the receiver's fit of the path was off by 30% of the signal on the first listen, 14% on the second and 13% on the third. Nearly all the gain came at the second listen, the first to use what the decoder believed.

This fits the reading in 2026-12-30.01472946 that listening again helps through the path fit. It does not prove it: nothing was run with the path fit held still.

- Measure: rms difference between fitted and true path, over the rms of the true one. Both are our signal through the path, compared with what was sent and smoothed over 33 samples (41 ms), all five copies together.
- On the first listen the fitted strength is mostly too high, and more so late in the second as the signal fades. Read off the picture, not measured.
- One run, chosen as a clear example: -9 dB, k3fef 40 m noise, seed 7, measured path.

refs: explain/journey/index.html:WAY, explain/journey/record.py:pack, 2026-12-30.01472946

<!-- dnote:entry 2026-12-30.11613289
timestamp: 2026-12-29T22:13:33-05:00
marker: finding
parent_commit: "ded9360"
headline: "The path fit from known symbols alone is 14% off, not 30%; refits on the reader's guesses make our signal look a third too strong"
supersedes: ["2026-12-30.02194717"]
-->
## 2026-12-30.11613289 · [finding] · The path fit from known symbols alone is 14% off, not 30%; refits on the reader's guesses make our signal look a third too strong · ded9360

The path fit the receiver makes from the known symbols alone is off by 14% of the signal in the traced run, not 30%. The 30% in the entry this replaces belongs to a later fit: before its first decode, cpm.begin fits the path three times, the last two with the reader's own softened guesses at the unknown symbols, and record.py had kept only the third.

Those two refits overestimate our signal's strength by about a third. Traced run (-9 dB, k3fef 40 m noise, seed 7):

| Fit | Off by | Strength, times true | Twist off by |
|---|---|---|---|
| known symbols only | 14% | 0.93 | 7.7° |
| after the two refits (pass 1) | 30% | 1.33 | 8.5° |
| pass 2 | 13% | 1.11 | 5.0° |
| pass 3 | 12% | 1.12 | 2.9° |

- Not only this run: with 30 made noises of the same power on the same signal and path, the third fit read 1.33 times too strong on average, and was further off than the first in all 30.
- With no noise the strength came out right (1.00).
- Softening the guesses is part of the cause: with them unsoftened the traced run gave 1.21, not 1.33. The rest is not explained.
- Reading hardly changed: 112, 115, 114 of 217 symbols right after the three fits; 102, 104, 104 on average over the made noises. Whether a fix would help decoding was not tried.
- So twist, which falls steadily over the passes, describes the gain from listening again better than the percentages do. Still not proof that the path fit is what helps.

Made noise and no-noise runs used one signal and one path. The scripts were throwaway.

refs: explore/cpm.py:begin, explore/cpm.py:listen, explain/journey/record.py:pack, 2026-12-30.01472946

<!-- dnote:entry 2026-12-30.11613813
timestamp: 2026-12-29T22:13:33-05:00
marker: decision
parent_commit: "ded9360"
headline: "Journey page reshaped by Rob's comments: a step for how the path turns our phase, and one leading from the channel to the code"
supersedes: ["2026-12-30.02194203"]
-->
## 2026-12-30.11613813 · [decision] · Journey page reshaped by Rob's comments: a step for how the path turns our phase, and one leading from the channel to the code · ded9360

The journey page (explain/journey/) is now 39 steps, reshaped by two rounds of Rob's comments and his replies. The order stands: channel first, then the code, then where they meet. What is recorded and what is made in the page is as in the entry this replaces.

Two steps are new:
- Twist: at three known stretches the expected wave turns until it lies on what arrived, and that angle is what the path did to our phase. Rob asked for this apart from the noise, so The air is now only about band noise.
- Why a code: all 651 bits heard in the traced second, wrong ones marked, message first and spare bits after. Rob found the jump from the channel to the code abrupt, and nothing had said why more signal helps.

Corrected:
- Path drew the receiver's third fit but called it the one from the known symbols. It now draws the real first fit, and Listen again gives twist error in degrees (see the finding logged with this entry).
- Twist first showed all five known symbols, and Rob saw that they differ. The first two bend to meet what came before; only the last three are the same every time.

What Rob's comments asked for, useful for later pages:
- Say what every color, axis and dot is, on the picture.
- Keep labels off the thing they point at, and keep the fits that matter away from where a circle of phases is cut open.
- Tie two pictures of the same thing together: Every route now marks which dots and which places belong to a column of odds.
- Plain sentences. He called a caption that asked a question and then answered it "the most claude sounding sentence ever"; that habit is gone from the captions.

The search map is in matplotlib's magma, his suggestion, tried without being sure he would like it.

refs: explain/journey/index.html:STEPS, explain/journey/record.py:pack, _dexplain_/journey-140e/log.jsonl

<!-- dnote:entry 2026-12-30.11614338
timestamp: 2026-12-29T22:13:34-05:00
parent_commit: "ded9360"
headline: "dexplain: resolving a comment takes its marker off the page"
-->
## 2026-12-30.11614338 · dexplain: resolving a comment takes its marker off the page · ded9360

In dexplain, resolving a comment now takes its marker off the page, whether it is resolved in the browser or from the command line. Rob asked for it: the circle stayed after he clicked Resolve.

Only that comment's marker goes; one belonging to another comment stays. Visiting a comment that is already resolved, through Show resolved, still shows where it was.

Tested in Chrome on a throwaway page: resolve this one, resolve another, revisit, and resolve by command line. A page already open must be reloaded once to get it.

refs: .claude/skills/dexplain/scripts/client.js:refresh

<!-- dnote:entry 2026-12-30.13724712
timestamp: 2026-12-29T22:48:44-05:00
marker: decision
parent_commit: "0f340cf"
headline: "Journey page tells the code on the time grid: spare bits tie columns, the two solvers take turns; compression is an appendix"
supersedes: ["2026-12-30.11613813"]
-->
## 2026-12-30.13724712 · [decision] · Journey page tells the code on the time grid: spare bits tie columns, the two solvers take turns; compression is an appendix · 0f340cf

The journey page's back half is now one line that stays with the receiver and tells the code on the same grid of odds by time that the reading steps use. 38 steps. Order after reading: real-run puzzle (only spare bits grow, wrong bits still fall), message first then spare bits, one real six-bit check, two sets of checks, the two taking turns, more signal, the listen-again loop, tries, text, recap. Shrinking, the block and the scramble are an appendix after the recap.

Why: Rob found the back half disjointed and asked for a linear story, starting from "something makes continuing to send help, but we have no idea how". Rejected, each after he saw it: a picture of the bits heard with the wrong ones marked (no teaching value), and toy bits (lost bit, second opinion, crossword). He asked for the time grid to be the illustration.

- More symbols help through the spare bits; the loop (he asked for the mechanism the first walkthrough called EM) only gets more out of signal already heard. The page says them in that order.
- The check, turns and more-signal steps run our code's two solvers in the page, on a steady path with noise made there: the one-check step at 0 dB, the other two at -5 dB, where it reads at about 1 s. At -9 dB on steady noise it needs about 1.7 s, too long to show the turns. These are not the recorded run.
- The one-check step's example is searched for, a clear case.
- Alone and Chained differ only in which dots count toward a column; the page now says so.

The page's recorded run, and what else is real or made, are as in the entries this follows.

refs: explain/journey/index.html:STEPS, explain/journey/index.html:solve, explore/gmsk.py:Code.soft, _dexplain_/journey-140e/log.jsonl, 2026-12-30.02194203

<!-- dnote:entry 2026-12-30.58543848
timestamp: 2026-12-30T11:15:43-05:00
marker: finding
parent_commit: "e2e118b"
headline: "Wave and code odds multiply: 112 and 96 of 217 symbols right alone, 141 together; the code adds little before 0.9 s of a 1.0 s read"
-->
## 2026-12-30.58543848 · [finding] · Wave and code odds multiply: 112 and 96 of 217 symbols right alone, 141 together; the code adds little before 0.9 s of a 1.0 s read · e2e118b

In the journey page's run, neither the wave nor the code alone picks many phases right on the first pass, but their product does. The code barely helps at all until most of the signal is in.

First pass at 1.00 s, likeliest phase right, of 217 data symbols: the wave alone 112, the code's own odds (from the other bits) alone 96, multiplied 141. Going into passes 1, 2, 3 the fused odds are right for 112, 140, 182; after the last decode, 217.

Each try, right before the code and when the try was over:

| signal | before | after | of |
|---|---|---|---|
| 0.50 s | 66 | 66 | 103 |
| 0.60 s | 75 | 76 | 125 |
| 0.70 s | 81 | 84 | 147 |
| 0.80 s | 87 | 93 | 173 |
| 0.90 s | 105 | 126 | 195 |
| 0.95 s | 108 | 165 | 208 |
| 1.00 s | 112 | 217 | 217 |

Firming one symbol with the code's odds and rereading, same signal and path, puts right both its neighbors (symbol 57, at 0.21 s: neighbors 44 to 70% and 31 to 64%). Glides overlap, so this is what rereading adds that the code cannot.

One run only: k3fef recording, -9 dB, seed 7. The table by try came from a throwaway script, not kept; the fused odds and the firmed symbol are recorded by the page's own script.

refs: explain/journey/record.py:firmed, explain/journey/index.html:FUSED, explore/cpm.py:Cpm.attempt, explore/talk.py:hear, 2026-12-30.11613289

<!-- dnote:entry 2026-12-30.58544388
timestamp: 2026-12-30T11:15:44-05:00
marker: decision
parent_commit: "e2e118b"
headline: "Journey page: slide 25 tells the outer loop in scenes, a growing chunk through a turbo black box; the code's insides are an appendix"
supersedes: ["2026-12-30.13724712"]
-->
## 2026-12-30.58544388 · [decision] · Journey page: slide 25 tells the outer loop in scenes, a growing chunk through a turbo black box; the code's insides are an appendix · e2e118b

Rob directed a new slide, 25, that tells the receiver's outer loop in five animated scenes, with the turbo code as a black box: wave through a phase fitter to a chunk; chunk and wave into the box; checksum fails; longer wave, all of it fitted again; passes after multiple iterations. The five steps on the inside of the code moved to an appendix, "Inside the box". 43 steps.

Why: Rob's own model is a Bayesian update (flat prior, phase evidence, parity evidence, checksum, more signal), and he wanted the page to follow it. A first rebuild with the box told as bits to phases, fuse, neighbors (now steps 29 to 31) did not satisfy him.

Words settled with Rob: a chunk is all the signal so far, as phase probabilities, and it grows; a try is one round of the outer loop, a pass one of the inner; a symbol is one phase, three bits.

- Slide 25 teaches, it does not report: the updated probabilities are invented (narrowed), it passes on the second try, and the new stretch is drawn too large. The measured probabilities and the wave are from the run.
- Rob is content to leave out the phase refit hidden in the box, and why more data helps; that is to come when the box is explained.
- Each try starts from flat priors on the whole signal. The last try's conclusions are not reused, or the same checks would count twice.
- Steps 26 to 35 still use the older words ("the reader", "spare bits", "the box") and partly repeat slide 25.
- A step can now have scenes with their own stepper.

refs: explain/journey/index.html:outer, explain/journey/index.html:narrowed, _dexplain_/journey-140e/log.jsonl

<!-- dnote:entry 2026-12-30.59372387
timestamp: 2026-12-30T11:29:32-05:00
marker: decision
parent_commit: "2931dba"
headline: "dexplain: a step can play in scenes, one picture that develops, with its own stepper and a check of every scene"
-->
## 2026-12-30.59372387 · [decision] · dexplain: a step can play in scenes, one picture that develops, with its own stepper and a check of every scene · 2931dba

A step of a dexplain page can now play out in scenes: one picture that develops through a process, started scene by scene from a small stepper, each scene with its own headline. It is in the skill's rules, its template (a working two-scene step) and its check, which visits every scene and looks when it has played out.

Why: Rob liked how slide 25 of the journey page came out, built scene by scene to his direction, and asked for the idea to go into the skill. A note in the style rules alone was not enough: the 1.5 second limit on reveals ruled scenes out, and check saw only the first scene.

Rob's choices on slide 25, now the rule:
- the stepper looks unlike Back and Next, and its back button on scene 1 plays the scene again
- Back shows on the first and last scenes, Next only on the last
- things move to their new places between scenes instead of vanishing and reappearing
- short labels in the picture instead of a caption

Added by Claude, accepted by Rob for slide 25 too: the arrow keys and a clicker go through the scenes before leaving the step.

Kept as it was: what is invented must be said to be invented on the step. Slide 25's narrowed probabilities do not say so; that is an exception for that page, not a precedent.

The journey page keeps its own older names (stage, stages, heads); the template's are scene, scenes, playing.

refs: commit 8c2506c, commit 2931dba, .claude/skills/dexplain/references/page-shape.md, .claude/skills/dexplain/references/contract.md, .claude/skills/dexplain/assets/template.html:toScene, .claude/skills/dexplain/scripts/dexplain.py:check, 2026-12-30.58544388

<!-- dnote:entry 2026-12-30.59595796
timestamp: 2026-12-30T11:33:15-05:00
marker: finding
parent_commit: "051edcf"
headline: "dexplain works through a symlink in another project, once uv is kept from taking that project's environment"
-->
## 2026-12-30.59595796 · [finding] · dexplain works through a symlink in another project, once uv is kept from taking that project's environment · 051edcf

The dexplain skill can be symlinked into another directory's .claude/skills/ and used there. Its records go to that project's own _dexplain_/, and nothing in the skill is tied to this project.

It needed one fix. When the other directory has a pyproject.toml, `uv run` on the linked script took that project as its own: it made .venv and uv.lock there and installed its dependencies, and if they could not be resolved dexplain did not run at all. dexplain.py now opens with an inline script block (requires-python >= 3.10, no dependencies), so uv runs it apart from any project.

A gotcha for testing this (uv 0.12.21): uv goes by the script's path as typed. Called by its real path from inside the same project, the unfixed script ran fine; only the path through the link showed the fault.

Checked through a link, in a scratch project whose dependencies cannot be resolved (2026-12-30): open, check on every step and scene, and stop all work, and no .venv or uv.lock appears. Commenting in the browser was not tried there.

Still so: the skill is on the fountain-idea branch and not on main, so a link to it breaks when this repo has main checked out. Claude suggested moving it to claude_tools, where the ddag and dviz links point; Rob has not decided.

refs: commit 051edcf, .claude/skills/dexplain/scripts/dexplain.py

<!-- dnote:entry 2026-12-30.59981871
timestamp: 2026-12-30T11:39:41-05:00
marker: decision
parent_commit: "7659e9c"
headline: "Journey page: slide 25 names each chunk's symbols, small and faint over the bars, not beside them"
-->
## 2026-12-30.59981871 · [decision] · Journey page: slide 25 names each chunk's symbols, small and faint over the bars, not beside them · 7659e9c

On slide 25 of the journey page (the step named Rob), every chunk now says which symbol each part is: symbol 1 to 4, then symbol N after the dots. The names are small and faint and lie over the bars themselves, in all five scenes, and move with the chunk.

Why: Rob asked for the labels in a page comment. The first try put them beside the chunk at normal size; Rob found it crowded and asked for smaller words laid faintly over the bars.

Choices made by Claude, shown to Rob and not objected to:
- when the chunk grows, the added symbols are N+1 to M, in the blue that already means new signal
- symbols 1 to 4 are named low in their block and the rest in the middle. The places are fixed by hand for this run's odds, so that no name lies on a long bar; if the run's data or the symbols shown change, look at them again
- a comment on a chunk now records the name on the picture as symbol, and the symbol's number in the traced run as inRun. Older comments have the run's number under symbol

refs: commit 7659e9c, explain/journey/index.html:names, explain/journey/index.html:PROBE, comment cc53187 in _dexplain_/journey-140e/log.jsonl, 2026-12-30.58544388

<!-- dnote:entry 2026-12-30.60526881
timestamp: 2026-12-30T11:48:46-05:00
marker: decision
parent_commit: "1d11953"
headline: "dexplain: every page has a corner icon for full-screen presenting, Esc leaves; step numbers, Back and Next go"
-->
## 2026-12-30.60526881 · [decision] · dexplain: every page has a corner icon for full-screen presenting, Esc leaves; step numbers, Back and Next go · 1d11953

Every dexplain page now has a faint icon in the top right corner that fills the screen for presenting, and Esc leaves. The icon shows whenever the page is not full screen.

Why: Rob wanted what Google Slides has, a discreet icon into a presentation mode and Esc out of it, and then asked for the icon on every page, not only new ones.

How it behaves:
- Full screen hides the step numbers, Back, Next and the Comments button. The headline, picture, caption and the step's own controls stay and grow with the screen. The keys or a clicker turn the steps, and right-click still comments.
- It lives in the page, not the server, so a page opened from disk or mailed has it. The journey and modulation pages were given their own copies.
- On any other HTML page the served comment layer adds the same icon. There it only fills the screen: nothing is hidden or resized, and it is gone when the file is opened from disk.

What to keep on screen was Claude's choice, shown to Rob, who called the result great.

Checked in headless Chrome (2026-12-30): one icon on all 43 and 23 steps and on a plain page, none in full screen, and no step scrolls at 1366 x 768 or 1920 x 1080. A real press of Esc was not tested: the browser handles that key itself, and a simulated press does not leave full screen.

A gotcha: sizes grow through --u in the :fullscreen rules, so a new control sized in pixels needs its own rule there.

refs: commit 63816e4, commit 1d11953, .claude/skills/dexplain/assets/template.html:present, .claude/skills/dexplain/scripts/client.js:presenting, .claude/skills/dexplain/references/page-shape.md
