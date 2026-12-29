# Getting nearer the Shannon limit: everything tried, 28-29 December 2026

One night of trials on our 8-tone modem, and a port of the best receiver fix to Rust the next morning. This page lists every idea by topic, with its result. The unedited log, with commands, full tables and corrections, is `shannon-diary.md` beside it: times in brackets below, like (22:46), are the headings there.

**Outcome: none of the code was merged.** On weak signals the best version delivers a good deal more in simulation, but nothing helped at 0 dB and above without giving up constant power, and the one part ported to Rust saved only about 3% on real recordings.

## Where the code is

| What | Branch | Commit | Start with |
|---|---|---|---|
| All the trials (Python) | `experiments/shannon-limit` | `9befb8c` | `limit/final/README.md`, `limit/BASELINE.md`, `limit/ORCHESTRATOR.md` |
| The receiver fix in Rust | `experiments/weak-signal-receiver` | `64889f1` | `native/rx/src/recv.rs:attempt`; `--weak off` gives the old receiver |

Both branch off `3a3d735` and were local only when this was written. The log entries of that morning give the names without `experiments/`. To read a file without switching: `git show 9befb8c:fountain_idea/limit/BASELINE.md`. Paths below that start with `limit/` are on the first branch.

## How it was measured

- 128-byte messages of random bytes, place and size told to the receiver, 500 Hz wide, constant power unless said. Shapes whose power varies are judged at equal **peak** power.
- Channels: `white` (steady), `measured` (our own recorded paths), `quiet`, `moderate` (1 ms, 0.5 Hz) and `disturbed` (2 ms, 1 Hz). SNR in 3 kHz against noise that does not change.
- "Shipped" is the Python receiver on `fountain-idea`; "patient" is the same with the early give-up rule off. Many gains are quoted against patient, so that the rule's own cost does not look like an idea's gain.
- Usually 40 paired trials a cell. Tuning and checking used different seeds, except where noted.

## Starting point (22:43)

| | -15 dB | -12 dB | -6 dB | 0 dB |
|---|---|---|---|---|
| White noise, bit/s | 58 | 116 | 300 | 481 |
| Share of Shannon | 46% | 50% | 45% | 34% |
| Fading, bit/s | | 74-89 | 203-230 | 383-405 |
| Share of Shannon averaged over the fading | | 35-42% | 36-41% | 31-35% |

## Best result, on unused seeds (29 Dec, 08:15)

Gain in bit/s over shipped, white / measured / moderate / disturbed:

| | -12 dB | -6 dB | 0 dB | Computing |
|---|---|---|---|---|
| Receiver fixes only, same signal on the air | +8 / +11 / +9 / +21% | +1 to +2% | 0 to +1% | 1.1-1.3x at -12 dB, 1.2-1.9x above |
| Fixes and the 64-valued code (`final`) | +19 / +26 / +18 / +34% | +1 / +7 / +4 / +9% | -1 to +2% | 1.2-1.5x at -12 dB, 2.2-3.9x above |
| Fixes, then 2 phases after 4.5 s (`final_turbo`) | +13 / +26 / +15 / +28% | +2 / +5 / +2 / +3% | 0 to +1% | not timed on a quiet machine |

`final` reaches about 60% of Shannon in white noise at -15 dB and 59% at -12 dB. It was never checked for false reads on many trials, for mistuning, or with the size unknown.

## Where the bits go

- **On measured paths** at -12 / -6 / 0 dB, bit/s: Shannon 220 / 555 / 1102; what 8 phases can carry 173 / 359 / 550; after known symbols 153 / 303 / 467; our receiver told the true path 113 / 256 / 412; shipped 90 / 231 / 384 (23:17, 23:49).
- **From -6 dB up the alphabet is the largest loss.** 8 phases carry 79 / 62 / 48% of the fading Shannon figure at -12 / -6 / 0 dB, even with a perfect code (22:50). At -12 dB the alphabet, the code and loop, and the path fit each take about a fifth.
- **Not knowing the path is the largest open loss on fading.** Given the true symbols to fit the path, the best turbo receiver would still save 14-24% of its airtime at -12 dB (02:46, 02:47). That is a kind ceiling: up to about half of it may be the unavoidable price of an unknown path.
- **The peak limit costs little on weak signals:** under 10% below about -3 dB (22:21).

## What was tried: shape of the signal

| Idea | Result | Verdict |
|---|---|---|
| 346 constant-power shapes: 2 to 16 phases, many glides and steps (22:34, 22:41) | Best is 4-8% over ours at -15 to -9 dB, and only if read as a whole; picking the best of many flattered it by 3-5% | Ours stays |
| Longer glides with the 64-valued code (03:32, 03:33, 03:45) | Paper +1 to +5% up to 0 dB; receiver -0.4 / -1.9 / -1.5% at -12 / -6 / 0 dB, +3% at +6 dB | No |
| 2 phases at 400 symbols/s throughout (22:53, 23:22, 23:52) | +13 to +18% over patient at -12 dB on every channel; -8% at -6 dB in white noise, -22% at -3 dB (tuning seeds) | Weak signals only |
| 2 phases with today's glide (22:42) | A lobe sits at the 26 dB line, so the width is not safe; the 3-symbol raised cosine is | Use the latter |
| 8 phases first, 2 phases later (23:22, 23:52, 00:40) | Keeps 40-65% of the 2-phase gain (+4 to +11% at -12 dB), about level for strong signals; best turn 4.5 s for 128 bytes, scaled with length | Best with the turbo code; pointless with the 64-valued one (03:05); makes weak signals harder to find |
| 16 phases for the first 1.4 s (23:28, 23:53) | +18% at +9 dB, +4% at +6 dB, 2-5% worse from +3 dB down | No |
| 4 phases between the 8 and the 2 (01:09) | Nothing | No |
| 8 phases, faster, through a filter at the sender (22:35, 00:24) | At 0 dB +10% in white noise, 0 to +3% on fading; +12 to +21% at +3 and +6 dB; -8 to -14% at -6 dB, -18% at -12 dB; peak 0.9 dB over the mean | Strong signals only |
| 4 phases through the same filter (00:47) | +4 to +7% at 0 dB on every channel, about level at -6 dB, -6% at -12 dB | Middle strengths only |
| Three-part stream: filtered 8, filtered 4, then 2 phases (`final_open`; 01:34, 02:42) | +3 to +10% at 0 and +6 dB, but 2 to 10 points behind the two-part stream from -12 to -6 dB | A variant for strong listeners |
| Four-part streams (01:53) | No better than three | No |
| Telling the receiver about the filter (00:38) | Slower, or 2% better on weak signals only | No |
| Amplitude as well as phase, linear shapes (22:22) | 35-40% worse at -15 dB, level near 0 dB; +26 / +51% at +3 / +6 dB on paper | Only for a separate strong-signal mode; never built |

## What was tried: the code

| Idea | Result | Verdict |
|---|---|---|
| Code over 64-valued symbols, two 8-phase symbols each, trading whole symbols with the search (01:04, 01:52, 03:10) | Alone it only ties the turbo code (00:40). With the search: +13 to +19% over patient at -12 dB, +1 to +7% at -6 dB, level above | Best of the night; changes what is sent |
| Giving the turbo code as many passes (02:50) | 40 passes no better than 20, so the gain is the code's | |
| 256 to 1024 values (00:40) | 2-4% better alone at low rates, for much more work | Not used |
| Fewer decoder rounds and earlier stops (03:52) | Same airtime for 44-72% of the work | In `final` |
| New parity below rate 1/5 instead of repeats (22:22, 22:33, 23:26) | 5-6% for the code alone; 1-2% at -15 dB in the receiver, no gain or a loss at -18 dB | Hardly worth it |
| 16-state encoders; a third encoder (22:22) | Both worse than today's | No |
| A separate code for each symbol's third bit (22:36) | Much slower | No |
| Evenly spread parity; repeating only message bits (22:36, 23:03) | Nothing, or a loss | No |

## What was tried: the receiver

| Idea | Result | Verdict |
|---|---|---|
| No early give-up (22:43) | Never later; 10-12% less airtime at -15 dB in white noise and at -12 dB on `quiet` and `disturbed`; 1.3-1.9x the work | Rule replaced |
| New give-up rule, judged by how much was heard (22:46, 23:33) | Most of that gain for 1.1-1.3x the work | Win |
| Skipping tries that cannot work yet (23:03) | Saves work; must not skip far (00:20) | Win |
| Gentler loop for weak signals: refine the path first, then fit it only to what the decoder says of each symbol from elsewhere, feed back 80% (22:44, 23:45) | +5 to +8% over patient at -15 and -12 dB on every channel; harmful on stronger signals, so it needs a switch | Win |
| A try every 2.5% instead of 5% (01:49) | 1-1.5% for 1.6-2x the work | No |
| Carrying beliefs from one try to the next (22:22) | Slower: it locks into its own mistakes | No |
| Damping the feedback at -6 dB; other scalings of the soft bits (22:22, 23:03, 23:14) | Nothing or a loss; but the scaling we have must stay | No |
| Better first look at the path (23:43, 01:25) | 7-25% more information at the first look buys 0.5-1.5% airtime: the loop finds the same things later | Not worth it |
| Leaving each symbol's own samples out of the fit (23:56) | Loss | No |
| Weighing beliefs by how sure the path is (03:07); searching over a leftover path error (03:23) | Within 1% either way; recovers 0-2% of the gap | No |
| Correcting the 64-valued code's beliefs (03:30, 03:46) | Off by 25-33%, but only in tries that fail anyway | No |
| Longer echo reach, 5 ms (22:43) | 2-3% on measured paths, nothing on `disturbed` | Open |

**Why the weak-signal loop stalls** (22:50, 03:12): the receiver fits the path to its own guesses, and the fit then confirms them. Told the true symbols, the same code and search need 14% less airtime at -12 dB in white noise. A try that fails is short of information from its first pass, so nothing done later in the loop can save it.

## What was tried: known symbols and finding the signal

| Idea | Result | Verdict |
|---|---|---|
| Known runs every 60 symbols instead of 40, opening of 10 instead of 20 (03:10, 03:49, 04:02) | About 4% more bit/s once the signal is found | No: breaks finding |
| Known runs every 80 (23:28, 03:10) | +5 to +6% on a steady channel; up to 20% worse on `disturbed` | No |
| Twice as many known symbols (23:49) | 6% worse | No |
| Opening of 10, runs still every 40 (03:22, 04:02) | As easy to find, worth +0.4% | Not worth it |
| Finder listening for 16 s instead of 8 (03:22) | Finds far more weak signals; see below | **Promising; false finds on real bands not measured** |

Signals found, of 40, by `explore/find.py` (03:22):

| | white -12 dB | white -15 dB | disturbed -12 dB | disturbed -15 dB |
|---|---|---|---|---|
| Today, 8 s window | 40 | 23 | 27 | 5 |
| Runs every 60, opening 10 | 39 | 2 | 10 | 0 |
| 8 phases then 2 | 39 | 1 | 11 | 1 |
| Today, 16 s window | 40 | 40 | 40 | 23 |
| Runs every 60, opening 10, 16 s window | 40 | 25 | 35 | 4 |

## Independent checks

Done on the turbo-code version `final_turbo`, not on `final` (01:59 to 03:15): no leak from sender to receiver; no false reads (reckoned at worst 2 in 100,000 messages, for a strong signal that cannot be read, where it looks at up to 7 times as many checksums as today); width 500 Hz by density and 391 Hz by total power, as today; gain holds when off by 5 Hz and 5 ms or drifting 0.1 Hz/s. One fault found and mended: the turn to 2 phases came at a fixed time whatever the message size. For `final`, only peak and width were checked (03:53).

## The receiver fixes in Rust, on real recordings (29 Dec, not in the diary)

Give-up rule and gentler loop, ported behind one switch and used only when the first look hears under 200 bit/s.

| Test | Old | New | Change |
|---|---|---|---|
| Simulated, 128 bytes, white -12 dB, 30 signals | 8.87 s | 8.25 s | -7% (Python 8.90, 8.24) |
| Simulated, 128 bytes, disturbed -12 dB, 30 signals | 12.52 s, 28 read | 11.48 s, 30 read | -8% (Python 12.54, 11.47) |
| Real recordings, size unknown, -12 dB, 217 signals | 8.06 s | 7.80 s | -3.3% |
| The same at -6, 0 and 6 dB, 651 signals | | | -0.1% or less |
| Whole-band receiver, -12 dB, 260 signals | 4.85 s | 4.70 s | -3.0% |

- All 868 signals of the third and fourth rows read either way, none wrongly; nothing read on 27 empty-band recordings. At -12 dB 67 were sooner, 10 later, 140 the same.
- **Cost:** reading takes 1.4 times the computing, the whole 48 kHz receiver about a quarter more.
- **Using the new rule on every signal** cost 1.5 times or more and gained almost nothing at -6 dB and above, so it was limited to weak ones.
- **Skipping one try after a hopeless one** cut the reading work on the tuning set from 1.36 to 1.26 times; left out to keep the change small.
- **Not a fault of the change:** in the whole-band file `w30`, the signal at 76.7 s is read or missed depending on the number of reading threads, in the old receiver too.
- **Why less than in simulation:** not established. Real traffic is mostly shorter, and the Rust receiver already uses padding as known bits.

Held to a Pi-sized share of the Mac in Docker, live-paced, one run each. The shares rest on remembered speed ratios:

| Stands for | Band | Read, old / new | Mean airtime, old / new |
|---|---|---|---|
| Pi 4 | 192 kHz, full search | 61 / 61 of 64 | 4.23 / 4.25 s |
| Zero 2 W | 48 kHz, full search | 15 / 15 of 16 | 4.97 / 4.97 s |
| Zero 2 W | 192 kHz, lean search | 59 / 59 of 64 | 4.53 / 4.70 s |
| Half a Zero 2 W | 48 kHz, lean search | 10 / 6 of 16 | |

## Not tried

- A search that hands the code pairs of symbols; the likeliest way to make a longer glide pay (03:45).
- The 64-valued code with unknown message size, or with padding as known bits. Both would have to be rebuilt for it.
- Interference from other stations, for any of the new versions in simulation.
- A finder with a 16 s window on real bands.
- A separate denser mode for strong signals.
- Anything on a real Raspberry Pi.
