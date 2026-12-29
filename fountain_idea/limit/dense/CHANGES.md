# What differs from `explore/cpm.py`

Two ways of running the dense shape were built. Both send the same samples.

## 1. `modems.py:g22` and friends: nothing in the receiver changes

`explore/cpm.py` is imported untouched. Two things are added from outside:

- a `KINDS` line at run time, `KINDS["8hs22"] = (8, 22, 11, half sine, 2)`: today's 8 phases and pulse at 22 samples a symbol
  (363.6 symbols/s) with the receiver thinned to 2 samples a symbol (727 Hz);
- class `Filtered`: `send()` passes the sent samples through a symmetric 45-tap Hamming low-pass (2 symbols long, cut-off
  0.40 symbol rates = 145 Hz, `scipy.signal.firwin(45, 145.45, fs=8000)`, applied with no delay). `receive()` is the inner one.

The receiver is not told about the filter. Its path fit (five copies one receiver sample apart) takes the filter for an echo.

## 2. `cpmf.py` (`modems.py:k22`): the receiver knows the filter

`cpmf.py` is `explore/cpm.py` with four changes, applied by `build.py` (run `diff explore/cpm.py limit/dense/cpmf.py`):

1. `FILTERS = {}`: kind -> symmetric low-pass taps at 8 kHz. A kind without an entry behaves exactly as in `explore/cpm.py`.
2. `wave()`: the sent samples pass the kind's filter (no delay).
3. `table()`: the table of what each history looks like at the receiver holds the FILTERED samples (the unfiltered waveform is
   worked out at every 8 kHz sample the filter can reach, filtered in the receiver's frame, then thinned), so the five path
   copies stay free for the channel. Symbols outside the history are at their mean, as before.
4. `listen()` took every sample's power to be 1 when judging how unsure it is of the signal (`var = 1 - |believed|^2`). A filtered
   signal ripples (table power 0.41 to 1.00, mean 0.82), so the power is now worked out from the table by a new function
   `rippled()` (a copy of `believed()` that averages powers and does not turn them). Without this the receiver sees a noise
   floor that is not there and is 20-40% slower at 0 and +6 dB.

Nothing else differs: same code, same known symbols (5 in 40, opening 20), same search size (512 histories), same tries.

## 3. The 4-phase shape and the two-part stream: again nothing in the receiver changes

- `modems.py:g22p4`: `KINDS["4hs22"] = (4, 22, 11, half sine, 2)` added to `explore/cpm.py` at run time, and the same 45-tap
  filter on the sent samples.
- `modems.py:s84_12` and friends: the same two `KINDS` lines added at run time to the `splice` track's `limit/splice/cpms.py`
  (untouched) with the known run for 4 phases (`ALIKE[4] = (0, 3, 1, 1, 1)`), a plan `(("8hs22", 1.2), ("4hs22", None))`,
  and the same filter over the whole sent stream. `s8` and `s4`
  (one part each) reproduce `g22` and `g22p4` trial by trial.
