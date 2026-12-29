# What the integrator must copy to get the 64-valued code

Two files. Nothing outside `limit/nonbin/` was touched.

## 1. `limit/nonbin/nb.py`: copy as it is

Self-contained (numpy, numba). It holds the field of 64, the nested graph, the encoder, the stream order, the decoder
(`bp`), the folding of copies (`gather`), the scale judge (`check_ll`) and the way back to the search (`spread`).
The modem uses only `nb.Code(1048, 6, base=37)` and those three functions.

## 2. `limit/nonbin/modem.py`: `limit/final/modem.py` plus these changes (each marked `NONBIN` in the file)

| where | change |
|---|---|
| imports | `from nonbin import nb as nbc`; `json`, `os` (only for the trace line) |
| `Modem.__init__` | new arguments `code="turbo"`, `base=37`, `rounds=8`, `weak_passes=20`, `bars=(.4, .8, .9)`, `still=(.02, 4)`; with `code="nb"` it builds the code, lays the units on the parts, and marks the leftover data symbols before each join as known |
| `Modem.symbols` | new: message -> code symbols -> units -> phases (top digit first, each data symbol turned by a known number) |
| `Modem.receive` | the skipping reads its two bars from `self.bars` when the new code is on; one optional line writes each try's trace to the file named by `NB_TRACE` |
| `Modem.loop` | first line hands over to `loop_nb` when the new code is on; `max(most, 20)` became `max(most, self.weak_passes)` (so the turbo code can be given more weak-loop passes too) |
| `Modem.loop_nb` | new: the pass loop for the new code (same shape as `loop`), and `SCALES` below it |
| factories | `NB`, `RULED`, `nbm`, `nb`, `nb_const` and the tuning variants at the end of the file |

With `code="turbo"` (the default) the file behaves as the integrator's: `nonbin.modem:final_weak40` with 20 passes gave the
same airtimes as `final.modem:final_weak` on the trials checked.

## The switch

    SWITCHES["nb"] = dict(code="nb", passes=24, weak_passes=40, rounds=24, weak=200., rule="ladder", skip=4., bars=(.5, .65, .75), still=(.02, 6))

It replaces `parity` (void with the new code) and `passes`; it brings its own bars for `rule` and `skip`.
`weak` keeps its meaning and its value (under 200 bit/s claimed), but is judged on the scaled likelihoods.

## What it does, in the receiver's terms

- A unit is one 6-bit code symbol or a multiplied copy of one: 2 consecutive data symbols on 8 phases, 3 on 4 phases, 6 on 2 phases.
- A unit never straddles a join. Each part carries whole units; the 0 to 5 data symbols left over before a join are sent
  as known symbols and lengthen the known run that closes the part. 16 phases (4 bits a symbol) are not supported.
- The search is untouched. Per data symbol it returns likelihoods with the prior left out; a unit's 64 likelihoods are the
  product over its symbols; all units of a code symbol fold into one vector; the vector is raised to the power (0.3 to 1)
  that makes the checks most likely (this replaces `honesty`, which needs the turbo halves); 24 decoder rounds; then each
  unit's prior goes back to the search as per-symbol marginals. No soft bit is formed. The 24-bit checksum is still the judge.
- Trace per pass, same meaning as before: (share of the message the scaled likelihoods claim, share the code believes of the
  message symbols, scale).
- Give-up rule: bars .5 / .65 / .75 at passes 1 / 3 / 5; standstill (under .02 gained over 6 passes) in the weak-signal loop
  only. The turbo bars (.4, .8, .9) cut reads short with this code, and standstill in the plain loop does too.

## What it is worth

`limit/nonbin/GRID.md`: 16 cells, seeds 2000-2039, 40 trials each, `nonbin.modem:nb` (= `nb_const`: 8 phases throughout, constant power).
Mean gain in bit/s over `8hs2-patient` +5.0% (worst cell -1.7%), against `final` +4.3% (worst -2.9%) and `final_weak` +3.8%.
The plan is `(("8hs2", None),)`: with this code the turn to 2 phases and the filtered openings both lose at the weak end.

One thing to change when copying: the bars. The verdict ran with `bars=(.5, .65, .75)`; the recorded tries say `(.5, .6, .7)` cuts no read
short (the others cut 1 in about 180) for 3% more listening. `limit/nonbin/replay.py` replays any bars on tries recorded with `NB_TRACE=file` and the rule off.

## Not done

- The Rust receiver (`native/`), the padding trick, `twice`.
- The group search (pairs on one trellis; 1 to 2.5% more on the model) and the 512-valued code for the 2-phase part.
- `honest=0` simply skips the scaling; it was not measured.
