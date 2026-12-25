# Handoff: networked HF data system with parallel senders

As of 25 Dec 2026. Written by Claude for Claude Code, from a claude.ai chat with Rob (K4KPI, Chattanooga).

## 1. The short version

Rob is designing an HF messaging network. His radio asks for messages, several networked stations send him fountain-coded packets **in parallel** on different frequencies, and he sends "done" when he has enough. One SDR watches the whole data segment and decodes whatever it finds.

**Where it stands: simulation only.** Nothing has been transmitted, and no network, server, or client code exists.

- A blind wideband DATAC3 detector works in simulation over 100 kHz.
- A six-carrier variant of DATAC3 works, and measures under 500 Hz (406 to 445 Hz with a clean transmitter).
- A sync bug that made the six-carrier version stall on strong fading signals is fixed.
- **Next step offered, not yet approved by Rob:** rerun the older wideband tests with the corrected script and add the six-carrier mode (section 7).

## 2. Design

### What Rob asked for or settled
- A chat-like interface. His radio queries the network for incoming messages.
- Senders are chosen using the SNR at which stations hear him.
- Senders use a fountain code, so any mix of packets from any stations counts.
- The senders don't need to hear "stop." Any station that hears it relays it over the network.
- FT8-rate frames are too slow (about an hour per page). About 500 Hz per signal is good.
- Ideal: any station can transmit anywhere in the allowed band, and an SDR finds and decodes everything.
- Stations listen automatically and use empty spots.
- He probably does not want to fork JS8Call.

### What Claude proposed (Rob has not explicitly confirmed)
- Stations share state over the internet, and only the end user is off-grid.
- Split roles: senders, plus many listeners, which can be receive-only.
- A safety cap (about 2x the expected packets) in case "done" is lost.
- Mid-stream feedback so the network can swap out senders he can't hear.
- "Query" and "done" use a weak-signal, FT8-like format.
- Choose a clear channel using reports from the receiver's end, the sender's end, and other listeners. Keep a 10 to 30 s history and recheck between packets.
- An "I'm here" switch with a timeout, so attended stations can use more of the band.
- Mode choice:

| Situation | Mode |
|---|---|
| Automatic segment, or attended station | DATAC3 (DATAC1 on strong paths) |
| Unattended reply elsewhere, about -2 dB SNR or better | Six-carrier |
| Unattended reply elsewhere, weaker | DATAC4 |

## 3. Modem facts

All use OFDM with QPSK, LDPC within the packet, and a CRC.

| | DATAC3 | Six-carrier | DATAC4 |
|---|---|---|---|
| Data per packet | 126 bytes | 126 bytes | 54 bytes |
| Time on air | 3.41 s | 5.06 s | about 5.4 s |
| Bit rate including preambles | 296 | 199 | 80 |
| Width at -26 dB, clean (density / total power) | 1,020 / 871 Hz | 445 / 406 Hz | 438 / 357 Hz |
| Width, peaks at amplifier limit | 1,035 / 902 Hz | 496 / 414 Hz | 496 / 406 Hz |
| Width, overdriven 3 dB | 1,328 / 1,032 Hz | 648 / 510 Hz | 570 / 473 Hz |

- "Nominal 500 Hz" for DATAC3 is misleading. Space DATAC3 signals **650 to 700 Hz** apart, so about four fit in an SSB passband.
- The six-carrier signal's peak-to-average ratio is about 5.0 dB versus 3.8 for DATAC3. At equal peak power it gives up about 1.2 dB.
- Rough time for a 500-word page (about 9,000 compressed bits) from one sender at 0 dB: DATAC3 45 s, six-carrier 1 min, DATAC4 2.25 min. These are estimates. Compression was assumed at 3 bits per character, not implemented.

### How the six-carrier version is made
A patch to Codec2's `datac3` definition:
- `nc=6`, `np=44`, `nuwbits=64`, `bad_uw_errors=18`
- 113-tap transmit filter (199.5 Hz cutoff)
- `rx_bpf_en=true` using `filtP400S600`
- `timing_mx_thresh=0.30`

**It replaces mode 12 (`datac3`) in the patched library.** It needs its own mode name and number before real use.

## 4. Results you can rely on

Corrected script, known packet position, equal average power, SNR in 3 kHz. Fading is a two-path channel (2 ms, 1 Hz). Percent of packets decoded:

| | Fade -4 | Fade -2 | Fade 0 | Fade +4 | Static 0 | Static +3 | Static +6 | Static +12 |
|---|---|---|---|---|---|---|---|---|
| Six-carrier, fixed | 22 | 74 | 95 | 99 | 66 | 87 | 93 | 97 |
| DATAC3 | 5 | 35 | 78 | 98 | 35 | 74 | 88 | 96 |
| DATAC4 | 84 | 91 | 96 | 98 | 87 | 90 | 96 | 100 |

300 to 500 packets per cell (DATAC4 static: 200). The static columns also include fading, and their blanker knew the simulated static level exactly, so they are somewhat optimistic.

**The sync bug:** the 0.10 preamble threshold copied from DATAC3 let noise or packet data cause false locks. A failed check wipes the receive buffer and can lose the real packet. Before the fix, the six-carrier version stalled at about 90% at +10 dB.

## 5. Results that need a rerun

These used a test script with a memory bug: `y[p:p+k].copy().ctypes.data` passed the decoder memory that Python had already freed. **Always keep the array alive, or pass a pointer into it.** Corrected DATAC3 figures moved by 0 to 6 points, so the conclusions probably hold, but these exact numbers are suspect:

- **Blind detection, 100 kHz:** found 1,791 of 1,800 packets. Blind decoding matched known-position decoding (1,542 vs 1,546).
- **S7/S8 noise with CW and SSB:** signals needed to be about one S-unit above the steady noise floor. Picking a clear channel recovered most interference losses.
- **Crowding, 40 kHz, 20 signals at once:** 58% at random spots, 78% on separate channels. This used a 500 Hz grid, which is too tight for DATAC3.
- **Channel spacing:** between two equal neighbors, 2% at 500 Hz and 97% at 600 Hz. With neighbors 10 dB stronger, 75% at 600 Hz and 98% at 700 Hz.
- **CPU:** detector used 0.3 to 0.5 of one core for 100 kHz. Decoding took about 0.2 s per candidate in unoptimized Python.

Full tables are in `docs/wideband-datac3-findings.md`. Its older sections include superseded numbers, marked as such.

## 6. Rules, frequencies, and prior art

Not legal advice. Recheck before any on-air use.

**US rules as read in this chat**
- Data is allowed only in the RTTY/data segments (47 CFR 97.305). On 40 m that is 7.000 to 7.125.
- Unattended stations may transmit freely only in the automatic segments (97.221(b)): 7.100-7.105, 10.140-10.150, 14.0950-14.0995, 14.1005-14.112, 21.090-21.100, 28.120-28.189 MHz, plus others on 80, 17, and 12 m.
- Elsewhere in the data segments, an unattended station may only answer a query from a station under local or remote control, using 500 Hz or less (97.221(c)). DATAC3 fails this. The six-carrier version and DATAC4 pass in simulation unless overdriven.
- Bandwidth is defined at 26 dB down (97.3(a)(8)). Two readings of that give the two widths in section 3.
- "Automatic" means no control operator at a control point (97.3(a)(6)). It does not mean "software sent the reply."
- A new mode's technical details must be publicly documented, and messages can't be encrypted.

**Questions for the ARRL:** Do several coordinated 500 Hz signals count separately? How many stations can one remote operator supervise? Which bandwidth reading applies?

**Candidate spots, from published lists only, not from listening:** 7.101-7.104, 10.147-10.150, 14.1085-14.1115, 21.0965-21.0995, 28.130-28.175 MHz.

**Mercury (github.com/Rhizomatica/mercury)** is the closest prior art, and worth studying before building a modem or framing layer.
- Open-source HF modem that includes DATAC3, DATAC4, and DATAC1.
- Its broadcast mode sends files with a RaptorQ fountain code and no return path.
- Not found in it: many senders to one receiver, network station selection, or whole-band decoding.
- Unknown: whether a receiver can combine broadcasts of the same file from different stations.
- Issue #837 reportedly covers the US 500 Hz problem. Only an excerpt was read.
- It is GPL-licensed. That matters if Rob wants to sell a closed-source app.

## 7. Next steps

1. **Rerun section 5 with the fixed `wb.py`, and add the six-carrier mode.** `wb.py` has DATAC3's sizes built in, so change these together:
   - Library: set `CODEC2_LIB` to the patched library.
   - `ND`: 25520 becomes 38720 (44 frames x 880 samples). `NP` stays 880.
   - `HALF` (290 Hz) and the 330 Hz decode filter: narrow them for a signal about 375 Hz wide, then retune the 0.28 detection threshold.
   - Slot lengths in `expA.py`, `expB.py`, and `expC.py`, which assume 3.4 s packets.
   - A wider grid than 500 Hz for DATAC3 in `expB.py`.
2. **Use real 40 m noise.** Zenodo record 848699 (VU2PTT) has 192 kHz-wide 40 m IQ in 15-minute files of about 565 MB. The chat workspace couldn't reach Zenodo. A recording from Rob's own SDR would also work.
3. **Build the fountain layer end to end:** split a message into packets, send from several simulated stations, and rebuild it. Never tested here. Rob has earlier chats covering a GF(256) fountain, RaptorQ, and patents, and he prefers patent-clean options. That code is not in this bundle.
4. **Check Mercury's broadcast code** for combining packets from several senders.
5. **Prototype the network:** query, station selection, channel assignment, stop, and safety cap, over a simulated link.
6. **Measure real transmit width** into a dummy load with an SDR. Rob hasn't said which radio or SDR he would use.

**Also untested:** oscillator drift, RTTY, FT8 and broadcast interference, contest crowding, SDR overload, and fast polar flutter.

## 8. Files and how to run them

| Path | Purpose |
|---|---|
| `build.sh` | Fetches Codec2 at the tested commit, then builds stock and six-carrier libraries |
| `six/six-carrier-datac3.patch` | The six-carrier modem, against Codec2 `e39d3f9` |
| `six/m.py` | Modem test core: transmit, channel, decode, width |
| `six/compare.py` | Fading and static comparison (section 4) |
| `six/repeatability.py` | Checks that the same input always gives the same answer |
| `sim/wb.py` | Wideband signal generator, blind detector, and decoder |
| `sim/expA.py`, `expB.py`, `expC.py` | Fading and static, crowding, and CW/SSB tests |
| `sim/spacing.py` | Channel spacing test |
| `sim/audio.py` | Makes the audio demo (needs ffmpeg) |
| `docs/` | Full findings and the audio demo |
| `results/` | `F_*.json`: raw per-packet results behind section 4 (`loose` = six-carrier before the sync fix, `strict` = fixed; the fixed +10 dB fading run is missing). `A`, `B`, `C.jsonl`: section 5 results from the older, buggy script |
| `scratch/` | One-off diagnostic scripts, for reference only. They contain old workspace paths, won't run as is, and some still have the memory bug |

Needs Linux, git, cmake, a C compiler, and Python 3 with numpy, scipy, and numba. The `sim` scripts also need Codec2 1.2 installed, or `CODEC2_LIB` set.

```bash
bash build.sh
STOCK=$PWD/build/stock/b/src/libcodec2.so
SIX=$PWD/build/six/b/src/libcodec2.so

python3 six/m.py $SIX 12 SIX width               # expect 445 / 406 Hz clean
python3 six/repeatability.py $SIX 12 SIX x       # expect the same count four times
python3 six/compare.py $SIX 12 SIX fade 500      # section 4 numbers
python3 six/compare.py $STOCK 12 DATAC3 static 300
python3 six/compare.py $STOCK 18 DATAC4 fade 300

cd sim && CODEC2_LIB=$STOCK python3 expA.py      # several minutes
```

This package was built and smoke-tested from a clean folder: build, width, repeatability, a short fading run, and wideband decoding of 5 of 5 packets. The full `sim` experiments were not rerun.

**Codec2 traps**
- Build with `-DHF_DATA=ON`, or the packet functions are missing.
- `freedv_rawdatacomprx` decoded nothing for this mode. Use `freedv_rawdatarx` with 16-bit audio.
- Mode numbers: DATAC1 = 10, DATAC3 = 12, DATAC0 = 14, DATAC4 = 18, DATAC13 = 19.

## 9. Working with Rob

- He's a data scientist, developer, and ham. He probes assumptions and prefers honest uncertainty to false precision.
- He asked for succinct results. Lead with the answer, and use short tables.
- Search the web when needed without asking first.
- Don't access his main Google account.
