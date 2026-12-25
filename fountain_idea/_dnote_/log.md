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
