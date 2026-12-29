# The native (Rust) code: what is where, and how to check it

How the workspace under `native/` is laid out and how its checks are run. Results and what was learnt are in the log (search "Rust", "whole-band", "soft bits"); this page only says where things are and how to repeat them.

## Crates

A cargo workspace. Std-only apart from `rustfft`, `num-complex`, `sha2`, and `serde_json` for tests and the test program.

| Crate | What it is | Its check |
|---|---|---|
| `squeeze` | The text compressor: port of `explore/squeeze/pred.py` and `plain.py` | `cargo test -p squeeze --release`: exact bytes on `explore/squeeze/fixed.json`; more cases in `squeeze/tests/extra.txt` when that file is there (it is kept out of git) |
| `tx` | Transmit side: numpy's random generator bit for bit (`npr.rs`), turbo code, symbols and waveform, block sizes, mask, stop pattern | `cargo test -p tx --release` against `tx/tests/ref.json`, which `tools/ref.py` makes from the Python modem |
| `rx` | Receive side: see below | the corpus and whole-band runs below; `rx/examples/stopcheck.rs` for the stop listener |
| `app` | The `fountain` program | `cargo test -p app --release` (text round trips, the benchmark's band) |

## The receiver's modules (`native/rx/src/`)

- `recv.rs`, `phase.rs`, `path.rs`, `turbo.rs`, `dsp.rs`: the decoder for one signal. Port of `cpm.py` / `gmsk.py` (tune, listen, fit_path, search, believed, turbo, loud, begin, attempt) and `talk.py` (fits, worth). Switches on `Receiver`: `honest` (soft bits scaled by a self-check before decoding), `thrifty` (a full try given up early), `pad` (padding bits treated as known, see below), all on, `shared` = 1.47 (neighbouring samples share noise, so the search's evidence counts for that much less; also divides the two bits-heard bars in `worth` and sharpens the first look's path fit to match), `top` = 1.5 (the self-check may scale soft bits up as well as down), and `piecewise` (first look over the last few seconds only; off). The Python has all but `piecewise` (`cpm.Cpm(honest=.5, thrifty=True, padding=True, shared=1.47, top=1.5)`, `explore/pad.py`); `shared=1, top=1` is the receiver before 2026-12-29's change.
- `told.rs`: the yardstick: place and size given, as `talk.told`.
- `band.rs`: the input split into channels 1.6 kHz apart at 3,200 samples/s, the last 10.5 s kept. Everything else reads these, so cost follows the width watched, not the input rate.
- `search.rs`, `lanes.rs`: first look. Per channel and time step, one FFT of (frame x known-run pattern) gives the fit at every frequency step; any 44 Hz bin over 8 times the channel's median is cut down first; fits are kept as bytes and added over run positions for windows of .5, 1, 2, 4, 8 s. `lean`: half the time and frequency steps. `Search::spread` shares the channels among threads. `lanes.rs`: eight channels side by side in processor registers, with a plain fallback.
- `confirm.rs`: second look, on a narrow stream with loud narrow spots removed; a promising place is watched every half second up to 8 s. `Runs::present`: is a tracked signal still there.
- `track.rs`: one found signal: its 1,600 samples/s stream and the tries to read it (port of `talk.hear`: size from the signal). `patient = false` makes a late try use all the signal there is.
- `pool.rs`, `whole.rs`: worker threads read the signals; the search and second looks run where `Whole::push` is called.
- `stop.rs`: the stop-signal listener (`Ear`, `going`), port of `explore/stop.py`.

Settings chosen by eye on real recordings: the 8x cap in `search.rs`; `SURE` 1.5 and `HOPE` 0.75 in `confirm.rs`; `STILL` 1.2 and `ABSENT` 24 in `track.rs`.

## The `fountain` program (`native/app/src/`)

| Command | What it does |
|---|---|
| `corpus DIR [--track [--whole] [--piecewise]] [--python] [--what contact\|page] [--jobs N] [--each] [--exact]` | The decoder on the corpus signals, beside the Python results. Plain: place and size given. `--track`: as the whole-band receiver reads a found signal, size not given. `--python`: decode as the Python first did (`honest=0, thrifty=False, padding=False, shared=1` there); a corpus made since the Python caught up compares with the default instead. Also takes the padding switches below, and prints full tries, checksums looked at and passed per case |
| `find FILE.wav [--lean] [--threads N] [--each] [--missed] [--dump FILE]` | First look only; `--dump` writes every raw hit |
| `rx FILE.wav [--lean] [--threads N] [--live] [--each]` | Whole band; with `FILE.json` beside it, scored against what was put in. `--live`: no faster than the clock |
| `say "TEXT" -o FILE.wav`, `hear FILE.wav` | Text to signal and back (`text.rs`) |
| `live --rate HZ [--format ...] [--centre HZ] [--lean]` | Raw I/Q on standard input from a radio's own program; messages printed as read (`live.rs`) |
| `bench [--rate HZ] [--secs N] [--signals N] [--snr ...] [--lean] [--live]` | Makes its own test band and says whether the machine keeps up (`bench.rs`) |
| `stop FILE.wav --call CALL --body HEX` | Listens for the "done" reply (`stopcmd.rs`) |
| `debug DIR FILE T` | One try at T seconds on a corpus signal, traced; `FOUNTAIN_DEBUG=1` traces any run |

In `corpus --track` output the columns after cpu/air are: seconds in full tries, fit, noise, search, number of tries, number of full tries, code.

## Test data (not in git) and how to make it

Run from `fountain_idea/`; the recordings are those named in `explore/lists/`.

```
uv run native/tools/corpus.py OUT explore/recordings/NAME.wav ...           # 236 signals with the Python results (about 6 minutes)
uv run native/tools/wide.py OUT $(cat explore/lists/scoring.txt) --stack 4  # whole-band files: 48 kHz, and four side by side (192 kHz)
uv run native/tools/ref.py                                                  # remakes tx/tests/ref.json
uv run native/tools/stop_ref.py OUT                                         # stretches for the stop listener
```

## Running the checks

```
cd native && cargo build --release && cargo test --release
./target/release/fountain corpus CORPUS_DIR                      # against the Python decoder
./target/release/fountain corpus CORPUS_DIR --track --whole      # the reading path alone
for f in WIDE_DIR/*.wav; do ./target/release/fountain rx $f; done | awk -f tools/sum.awk
cargo build --release -p rx --example stopcheck && ./target/release/examples/stopcheck STOP_DIR
./target/release/fountain bench [--lean] [--live]
```

`tools/sum.awk` adds up the `rx` output of many files by SNR: found, read, wrong, seconds of signal, computing.

## Other machines

Static Linux binaries from the Mac (targets added with `rustup target add`):

```
RUSTFLAGS="-C linker=rust-lld" cargo build --release -p app --target aarch64-unknown-linux-musl      # 64-bit Pi
RUSTFLAGS="-C linker=rust-lld" cargo build --release -p app --target armv7-unknown-linux-musleabihf  # 32-bit Pi
RUSTFLAGS="-C linker=rust-lld" cargo build --release -p app --target arm-unknown-linux-musleabihf    # original Pi Zero and Pi 1 (ARMv6)
RUSTFLAGS="-C linker=rust-lld" cargo build --release -p app --target x86_64-unknown-linux-musl
docker run --rm --platform linux/arm64 --cpus 4 --memory 512m -v DIR:/w alpine /w/fountain bench --lean
docker run --rm --platform linux/arm64 --cpus 0.22 --memory 512m -v DIR:/w alpine /w/fountain rx /w/FILE.wav --lean --live
```

Docker on an Apple-silicon Mac runs the 64-bit build directly and the 32-bit one under emulation: it checks that they work and how much memory they need, not how fast a Pi is. The last line above is the nearest thing to a Pi without one: a ready-made recording played no faster than the clock, with the container held to a share of one Mac core (`--cpus`). One Docker core ran the search at about the speed of one Mac core. Use `rx` on a file for this, not `bench`, which makes its band inside the same share. The container sees one core, so one search thread and one reading thread run. On a Pi: `./fountain bench`, then `./fountain bench --lean`, then `--live` added to whichever says yes. Windows has not been linked from the Mac.

To time something on a slow core of the Mac: `taskpolicy -b COMMAND` (background priority, small cores only). To profile: `/usr/bin/sample PID 5 -file OUT` by its full path.

## Padding as known bits (`rx/src/pad.rs`)

A block's padding is zero bytes under a known mask, so its bits are known to a receiver that knows where the text ends. The decoder estimates that end from the soft bits as it decodes and leans the bits after it toward their known values (`Pad::Guess`); the start-of-try gate counts only the bits this does not supply (`pad::START`). Both are the default. The size test never sees it. Nothing changes on the air.

| Switch | On | What |
|---|---|---|
| `--pad off\|guess\|lean` | corpus, rx, hear, live, bench | `off`: as before the change. `lean`: a fixed lean by position, no estimate |
| `--pad oracle\|all\|wrong` | corpus | The true end given (the ceiling); every bit given; padding given wrongly (two checks) |
| `--loose N` | corpus, rx | Which gates count only unknown bits: 1 earliest try, 2 bits heard before a full try, 4 the same inside it (default), 8 progress. `--loose 0`: none |
| `--step 1.01` | corpus | Tries 1% apart instead of 5%, for finer measuring |
| `--eager` | corpus, rx | Never give a full try up early |

`rx` ends with one `TOTAL` line: signals taken up, read, given up, unfinished, full tries, checksums looked at and passed, reading CPU.
