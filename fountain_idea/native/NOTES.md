# Native (Rust) transmitter and receiver: working notes

State on 2026-12-27 (three stretches of work that day; later sections supersede earlier figures). Nothing here is committed to git yet. Nothing has run on a real Pi: all timings are one core of an M1 Pro.

## What is here

A cargo workspace, std-only apart from `rustfft`, `num-complex`, `sha2` (and `serde_json` for tests and the test harness).

| Crate | What | Checked by |
|---|---|---|
| `squeeze` | The text compressor (port of `explore/squeeze/pred.py`, `plain.py`) | `cargo test -p squeeze --release`: exact bytes on `fixed.json` (27 messages) and 100 more |
| `tx` | Transmit side: numpy's random generator bit for bit (`npr.rs`), turbo code, CPM symbols and waveform, block sizes, mask, stop-signal pattern | `cargo test -p tx --release` against `tx/tests/ref.json` (made by `tools/ref.py`) |
| `rx` | Receive side, see below | the corpus and whole-band runs below |
| `app` | `fountain` test program: `corpus`, `debug`, `find`, `rx` | |

`rx` modules:
- `recv.rs`, `phase.rs`, `path.rs`, `turbo.rs`, `dsp.rs`: the decoder for one signal (port of `cpm.py` / `gmsk.py`: tune, listen, fit_path, search, believed, turbo, loud, begin, attempt; `talk.py`: fits, worth). `told.rs`: the yardstick, place and size given.
- `band.rs`: the whole input split into channels 1.6 kHz apart at 3,200 samples/s, last 10.5 s kept. Everything else reads these, so cost follows the width of the segment wanted, not the input rate.
- `search.rs`: first look, new design. Per channel and time step: one FFT of (frame x known-run pattern) gives the fit at every frequency step; power from a second small FFT; anything over 8x the channel's median in a 44 Hz bin is cut down first (without this, FT8 and the like give 100x more false finds). Fits kept as bytes; added over run positions for .5, 1, 2, 4, 8 s. `lean`: half the time and frequency steps.
- `confirm.rs`: second look on a narrow stream with loud narrow spots removed; a promising place is watched every half second up to 8 s. `Runs::present`: is a tracked signal still there.
- `track.rs`: one found signal: its 1,600 samples/s stream and the tries (port of `talk.hear`: size from the signal, full try when worth it). Gives up when the second look after 8 s is under 1.2 with no size settled, or the known runs stop fitting for 12 s.
- `pool.rs`, `whole.rs`: worker threads read the signals; search and second looks stay on the calling thread.

## How to run the checks

```
cd native && cargo build --release
S=/private/tmp/claude-501/s/128779377807/scratchpad      # test data, not in git; rebuild with the tools below if gone
./target/release/fountain corpus $S/corpus               # 236 signals, place given: against the Python decoder
./target/release/fountain rx FILE.wav [--lean] [--threads N] [--live]   # whole band; with FILE.json beside it, scored against what was put in
./target/release/fountain find FILE.wav [--lean] [--each] [--missed] [--dump FILE]   # first look only
uv run native/tools/corpus.py OUT explore/recordings/...wav ...   # makes the 236-signal corpus (about 6 min)
uv run native/tools/wide.py OUT $(cat explore/lists/scoring.txt) --stack 4   # makes the whole-band files, 48 kHz and four side by side (192 kHz)
```
Cross-building from the Mac works for `aarch64-unknown-linux-musl`, `armv7-unknown-linux-musleabihf`, `x86_64-unknown-linux-musl` with `RUSTFLAGS="-C linker=rust-lld" cargo build --release --target T -p app` (static binaries). Windows was not linked from here (needs its own libraries); the code is plain std Rust.

## Results so far

Decoder alone (236 corpus signals, place and size given): all read, none wrong, seconds of signal needed equal to Python's on every row; about 5-10x less computing than Python after the two speed-ups (path fit 10x, turbo 5-12x).

Whole band, 6 of the 48 kHz files (96 signals at -12..0 dB): found 90 (Python 91), read 89 (Python decoder told the place: 93), none wrong, 1 false track. Computing 0.066 core per second of 48 kHz in all (search 0.029, second looks 0.006, reading 0.030).

Whole band, 192 kHz (2 files, 128 signals):

| Search | Found | Read | Core per second of band: all | search only |
|---|---|---|---|---|
| full | 120 (Python 118) | 120 | 0.225 | 0.106 (Python 0.66-0.71) |
| lean | 118 | 117 | 0.136 | 0.037 |

Signal needed, where both read: ours about 10-20% more than the Python decoder that is told the place. That is the cost of having to notice the signal first (short messages mostly); Python's own blind figure on these files was not measured.

Reading one signal costs 3-6% of its airtime on the M1.

Slow-core check: the same 192 kHz search run on one of the Mac's small cores at background priority (`taskpolicy -b`), which came out 6.5-7.6 times slower than a big core: full search 0.83 of that core, lean 0.26. How that core compares with any Pi core was not measured.

## Reading a found signal: what was learnt (27 Dec, second stretch)

Benchmark for the reading path alone: `fountain corpus DIR --track --whole` runs `Track` on the 236 corpus signals (place given, size not), fed a twentieth of a second at a time. `--python` switches off everything below (decodes as the Python does); `--piecewise` turns on the incremental first look. Columns after cpu/air in this mode: seconds in full tries, fit, noise, search, number of tries, number of full tries, code.

1. Of the listens spent in full tries, 96% went into tries that failed: 73% on wrong sizes, 23% on the true size too early. The size test (`fits`) has a spread of 1.6-2.2 on wrong sizes, not 1 (its terms share parity checks), and for small blocks at -12 dB the true size often scores below zero until just before it can be read. So it cannot be a sharp gate.
2. The first look's soft bits claim too much at low SNR: the ratio (agreement of the code's halves and plain bits) / (agreement they claim) is 1.0 at 0 dB and up, 0.6 at -6, 0.2-0.45 at -12. `Receiver::honesty` measures it; `attempt` scales the bits down (two steps of scale *= ratio^0.5, floor 0.3) before each decoding. Signal needed, place and size given: -3% (contacts) and -5% (pages) at -12 dB, no loss elsewhere. The Python receiver does not have this.
3. `thrifty`: a full try is given up when the scaled bits hold under 0.75 of the bits needed, or the scale is under 0.35 (a wrong size mostly), or from the third pass on the decoder is not getting surer. Listens in full tries fell to about a quarter; about 3% of signals are read one try later.
4. With failures cheap, more sizes are tried: the best three by `fits` with a score over 0 (was: best two over 3), and for big blocks over 0.06 sqrt(bits) - 1. Contacts at -12 dB: 2.34 -> 2.17 s (Python blind 2.83, told 2.08).
5. Incremental first look (`piecewise`, `Settled`): works, saves a third of the work on pages, costs about 2.5% more signal (the settled part does gain from later tuning). Off by default.
6. `Track::patient = false` (set by `rx --live`): a try that comes late uses all the signal there is, so a slow computer makes fewer tries rather than falling behind.

Reading-only benchmark now (track, M1, other jobs running): contacts 2.17/1.10/0.75/0.63 s at -12/-6/0/6 dB (Python blind 2.83/1.35/0.85/0.73), cpu/air 0.03-0.06; pages 63.6/26.6/17.0/13.7 s (Python blind 67.1/27.1/16.8/13.3), cpu/air 0.044-0.055.

Whole band, all 18 of the 48 kHz files (288 signals): found 275 (Python 279), read 275 (Python told 283), none wrong, 1 false track; reading 0.020 core per second of band (was 0.028), all 0.056.

Live, 192 kHz lean, confined to the Mac's two small cores at background priority (`taskpolicy -b fountain rx FILE --live --lean --threads 2`): search at most 0.14 s behind, 58 of 64 read (Python found 58), none wrong, 0.66 of one such core in all.

## Third stretch (27 Dec): commands, faster search, Docker

New in `app`: `fountain say "TEXT" -o FILE.wav` / `fountain hear FILE.wav` (text.rs; text -> compressor -> block -> mask -> modem and back; checked both ways against the Python: 63 of 63 blocks identical, 12 of 12 Rust -> Python, 18 of 18 Python -> Rust), `fountain bench` (bench.rs; makes its own band, bounded memory, says whether the machine keeps up; `--live` paces it), `fountain live --rate HZ` (live.rs; raw I/Q on standard input from any radio program, prints each message as read; tried on recordings through a pipe only), `fountain stop` (stopcmd.rs + `rx/src/stop.rs`: the stop-signal listener, `Ear`, `going`, `gamma_sf`; `tools/stop_ref.py` + `rx/examples/stopcheck.rs` compare with Python: 131 stretches, same hint, slot and start, odds equal to 4 places; 0.014 s per listen against Python's 0.050).

Search (`search.rs` rewritten by an agent, `lanes.rs` new: eight channels side by side in registers, NEON / SSE with a plain fallback): same hits in the same places on all 20 files, full and lean (36 of 40 dumps byte-identical; in the other 4, seven `over` values differ by at most 0.01 because the new FFT rounds differently; found counts unchanged); one M1 core per second of 192 kHz: full 0.114 -> 0.047, lean 0.041 -> 0.020; `Search::spread(band, lean, threads)` shares the channels among threads (4 threads: 0.017 and 0.008 by the clock). `Whole::new` uses half the cores, at most 4 (`Whole::with` to choose). `Search::others`: seconds its helper threads worked.

`fountain bench` on the M1 (192 kHz, 120 s, 24 signals at -9/-6/0 dB, all read, none wrong): lean 0.043 of a core in all (calling thread 0.014), full 0.083 (0.034).

Docker (Apple silicon, so the speeds are the Mac's): the aarch64 musl build in `alpine` held to 4 cores and 512 MB reads 24 of 24, 60 MB at most; the armv7 musl build under emulation reads 4 of 4 on a short 48 kHz run. Holding the container to a share of a core (`--cpus 0.22`) to mimic a Zero 2 W's whole budget was not a fair test: bench makes the band inside the same budget. Redo with `rx FILE.wav --live` on a ready-made recording.

A race found and fixed in `track.rs`: the two give-up rules (second look's last word; known runs gone for 12 s) were judged whenever the worker thread got to them, with whatever tuning and size knowledge it had by then, so a busy or slow computer dropped long weak signals early (7 of 288 lost once the search got faster). Now both are judged at fixed points of the signal's own time (`sure8`, `verdict`, `still_there(runs, t)`). After the fix, all 18 files with 4 workers: found 275, read 275 (Python found 279, told 283), none wrong, 0.040 core per second of 48 kHz in all (search 0.014, second looks 0.005, reading 0.020). With 1 worker and the file fed at full speed, 269 are found: a hit within 250 Hz of a signal still being read is passed over (`Whole::near`), and one slow worker leaves signals unread for long. Live, reading keeps pace, but on a very slow computer this would cost signals that follow another closely on the same frequency; not yet addressed.

Open design points raised by the text work (for the user): a receiver that missed an earlier message of a contact decodes later ones as nonsense and cannot tell (the checksum covers the block, not the compressor's history); `hear`/`live` cannot tell which contact a message belongs to (each is read as a first message); both ends need the same `qso.txt` (gitignored) unless both use `--plain`; a very strong signal is also read faintly 3,200 Hz to the side (the channel filter's image; `hear` and `live` hide the copy).

Not committed: all of `native/`. Before committing, leave out `squeeze/tests/extra.txt` (its garbage-in cases make the compressor emit callsign-like strings learnt from the training texts) and make its test skip when the file is absent.

Ideas not yet tried: a quarter-second first window and an early second look, so strong short signals are noticed at about 0.35 s instead of 0.6-1.0 s (noticing, not decoding, now sets the time for 83 of 275 signals); an armv6 build (`arm-unknown-linux-musleabihf`) for the original Pi Zero, which on paper could manage 48 kHz with the lean search.

## Known gaps and next steps

1. Reading cost: see the section above. Left: first looks at 5% steps are now most of the cost (three listens over everything so far); the time from a signal's start to its being noticed adds 0.2-0.6 s on strong short signals.
2. Search cost: the per-frame median and the adding over run positions (120 row additions per step) are the next things to trim; channels could be 1.5x instead of 2x oversampled.
3. Real hardware: no Pi run yet. Rough expectation from core speeds only (Pi 5 core about a third of an M1 core, Zero 2 W core about a twentieth): 192 kHz lean search is about 0.1 of a Pi 5 core and about 0.7 of a Zero 2 W core.
4. Live input: `--live` only paces a file. No SDR input, no policy for skipping tries when the computer falls behind.
5. Not ported: the stop-signal ear (`stop.Ear`), CQ and turn-taking. `tx` has the stop pattern and waveform.
6. No `tx`/`rx` commands yet that take text in and give text out through `squeeze` (the pieces exist: `squeeze::Model`, `tx::sizes::mask`, `tx::cpm::Cpm::send`).
7. Joining a signal partway is still impossible (search looks for the start only).
8. Sender and receiver clocks that differ (sample-rate error) are untested; a long page with a cheap sound card may drift by more than the receiver allows.
9. From the ports: `pred.take` on an empty or corrupt code still teaches the receiver junk, so only call it on blocks whose checksum passed; `Code.__init__` has an unused random draw that must stay; a known run starting in the last 5 symbols of a frame keeps random phases.
10. The channel filter, the 8x cap, HOPE 0.75, STILL 1.2, ABSENT 24 were set by eye on the six files and need the full 18-file run and the tuning list.
