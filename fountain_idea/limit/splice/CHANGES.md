# What the spliced stream changes in `explore/cpm.py`

`cpms.py` = `build.py` applied to `explore/cpm.py`: everything above `class Cpm` is the original plus two insertions; the class is `body.py`.
With one part it returns what the original returns (give-up rule and padding off; both options are gone from the copy).

## Above the class (two insertions, nothing altered)

- `KINDS`: `2rc3` (2 phases, 20 samples a symbol, raised cosine over 3 symbols), `16hs2`; `ALIKE`: the known run for each alphabet.
- `Part`: one stretch in one alphabet: `at` (first audio sample), `k0` (first symbol), `n`, `m0` (first receiver sample), `M sps spr L b place bit twist`.
- `spliced(parts, vs)`: the sent signal. Frequency pulses of all parts are added, then summed to phase, so the phase runs on through the join and the glides overlap.
  A part's phase names count from the phase the part before ends on.
- `area table maps search believed moved loud` and `gmsk.fit_path smooth known_bits Code` are untouched.

## In the class, method by method

| method | change |
|---|---|
| `__init__` | `plan` = ((kind, end in s), ...) in place of `kind`. Known runs laid out per part with the same draws as before (seed 5 + part number), so part 1 is today's stream symbol for symbol. A part ends on the known run nearest its end time; the next opens with a run of 5. `turn[m]` (one complex number per receiver sample) brings each part's table to the first part's tuning and phase. `join` holds the first `L * spr` samples of each later part, which mix two alphabets but are all known. `flip` is flat. |
| `heard_parts(n)`, `when(n)`, `count(t)`, `certain(n)`, `believed(P)` | new. Parts in play; symbols to audio samples; seconds to symbols; known symbols as probabilities; `believed` per part x `turn`, with the join filled in. |
| `symbols send tries front` | through the parts. `front` turns the whole signal by the FIRST part's twist. Try times unchanged (with 16 phases first: the same grid carried on earlier). |
| `tune` | takes its reference from `self.believed(self.certain(n))`; pieces of 6 receiver samples. Otherwise as it was. |
| `cut` | length from `when(n)`. |
| `listen` | down to the weights `w`: only `believed` -> `self.believed`, `len(table)` gone. One path fit, one noise track over all parts. Then one `search` per part: samples x `conj(turn)`, echo copies x `exp(-j * (twist difference) * dec * TAPS)`, weight 0 on the first `(L before - 1) * spr before + 2` samples after a join and the last 2 before it (known symbols there, so nothing is lost). |
| `bits phases` | flat vectors of soft bits in the order sent; `phases(l, out)` writes into the unknown rows. |
| `begin honesty attempt` | the same steps on flat vectors; `slot = code.order[:d]`. One honesty scale for all parts. `P`, `prior`, `Q` have as many columns as the largest alphabet; a smaller one uses the first M and leaves 0 in the others. |

## Merging with a repaired loop

- A change to `fit_path`, to the noise or `doubt` lines of `listen`, to damping or to the number of passes goes in as it is.
- Anything indexing `x`, `before`, `slot` as (symbols x bits) must be made flat; anything calling `believed(P, table, L, spr)` must call `self.believed(P)`.
- Anything building `np.eye(M)[...]` or `1 / M` must call `certain(n)`.
- Conditions: all parts share `dec` (one receiver rate, 800 Hz) and every part starts on a multiple of `dec`.

# Round 2: the known symbols (`splice/pilots.py:best`), for `limit/final`

Base: `limit/final/modem.py` as of 01:52 (three-part `final`), frozen in `splice/modem_0152.py`; `final/stream.py` is used as it stands.

**Layout:** opening of 10 known symbols instead of 20; a run of 5 every 60 symbols instead of 40, in all three parts. Run content, the 5 known symbols on each side of a join, and the code stay as they are.

What to change:

1. The short way: pass `every=(60,), opening=10` to `Modem(...)`; `stream.Cpm.__init__` already takes both. Nothing else. This is `splice.pilots:native`, run on 7 cells only.
   Side effects: the 8-phase opening then ends at 0.52 s instead of 0.62 s and the 4 phases at 4.58 instead of 4.48 s, because a part ends on the nearest known run.
2. The way that was measured on all 16 cells (`best`), two more pieces, both in `pilots.py`:
   - `Laid.__init__`: each part keeps the length it has today (`p.n` from today's layout); runs that would end within `max(gap // 2, 5 + run)` symbols of a join are dropped and the last 5 symbols before the join are known.
     `turn`, `join`, `flip` are then worked out again exactly as in `stream.Cpm.__init__`.
   - `Pilots.tries`: try j falls when as many coded bits have arrived as at today's try j, on the last unknown symbol, so never at the end of a known run.

The transmitter and receiver must change together. Not tested: `explore/find.py` and `talk.py` look for these very runs (`m.starts`), so blind finding has a third fewer runs and half the opening to work with.
`stream.Cpm` has no `starts`; whoever ports it must build them from the new layout.
