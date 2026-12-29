# `iterate.fixed:best`: what differs from `explore/cpm.py`, and where

`best` is today's signal, stream, code, known symbols and search. Only `Cpm.attempt` differs, and only on weak signal:
a weak try runs the pass loop twice from the same start, first exactly as built, then (if that did not read) in a
weak-signal form. So every try the patient receiver reads, `best` reads: its airtime is never longer, signal by signal.
Nothing outside `limit/` was edited: `limit/iterate/both.py:Both` subclasses `probe.Probe`, which subclasses `cpm.Cpm`;
`Both.attempt` and `Both.loop` (45 lines) are the whole change.

Run: `uv run --with numba --with numpy --with scipy python limit/bench.py --modem iterate.fixed:best ...`

## The change, in `Cpm.attempt` (explore/cpm.py lines 205-228)

0. **Two runs of the pass loop per weak try.** `begin` is called once. The loop of lines 209-227 runs as built
   (`Both.loop(begun, n, False)`). If it reads, or the try is not weak (step 1), that is the result. Otherwise the loop
   runs again from what `begin` returned (fresh copies of `P` and `prior`, `ext` and `before` zeroed, `scale = 1`,
   `self.heard` put back to its value after `begin`) in the weak form of steps 2-4 (`Both.loop(begun, n, True)`).

1. **The switch, taken once per try, after line 214** (the first soft bits `x`, already scaled by `honest`, `loop == 0`):

       weak = known_bits(x) / x.size < 0.25

   `known_bits(x) / x.size` is what the soft bits claim, in bits per sent bit. Measured on white noise: 0.06-0.11 at
   -15 dB, 0.14-0.27 at -12, 0.26-0.30 at -9, 0.39-0.45 at -6, 0.60 at -3. If `weak` is false the try is over after the as-built run.

2. **Weak form, straight after its first soft bits: four more path refinements before the first decode**, the same step
   `begin` already does twice (line 200), then the soft bits again:

       z = raw - loud(raw - self.heard, self.R) if self.notch else raw
       for _ in range(4): g = Q ** .5 * prior; Q, state = self.listen(z, g / g.sum(1, keepdims=True), prior, state)
       x = ... lines 211-214 again (same `scale` carried on)

3. **Weak form: up to 20 passes** instead of 10 (line 209, `for loop in range(loops)`).

4. **Weak form: the last line of the pass (line 227).** As built:

       now = np.clip(full[slot], -30, 30); before = np.clip(now - x, -30, 30)
       prior[~known] = self.phases(before * sign); P[~known] = self.phases(now * sign)

   Weak form:

       now = np.clip(full[slot], -30, 30); before = np.clip(now - x, -30, 30) * .8
       prior[~known] = self.phases(before * sign); P[~known] = self.phases(before * sign)

   `P` is what `listen` fits the path and the noise to. As built it is the decoder's full belief, which contains each
   symbol's own soft bits and so agrees with the noise in that symbol's own samples. Weak, it is only what the decoder
   says of the symbol from elsewhere, scaled by 0.8 (the same scaling goes to the search's `prior`).

That is all. `listen`, `search`, `begin`, `tune`, `send`, `symbols`, `tries`, the code and its order are untouched.

## Settings `best` runs with

`both.Both(size, 40., kind="8hs2", padding=False, thrifty=False, auto=.25, damp=.8, loops=20, more=4)`

| setting | meaning | weak form | as-built run |
|---|---|---|---|
| `auto=.25` | the switch | | |
| share of a symbol's own soft bits in `P` | | 0 | 1 |
| `damp` | scaling of `before` | 0.8 | 1 |
| `loops` | passes | 20 | 10 |
| `more` | extra refinements before the first decode | 4 | 0 |

`iterate.fixed:auto25` (round 1) is the weak form alone on weak tries, without the as-built run first; it was 0.5-1.1%
slower than patient in two fading cells (moderate -6 dB, measured 0 dB), which is why `best` runs both.

Every other option of `Probe` (`genie`, `wscale`, `nheard`, `kno`, `temper`, `trust`, `stiff`, class `Loo`) is a
measuring tool or a trial that lost; all are off in `best`.

## For merging

- **Give-up rules (`code` track).** `best` runs with no give-up rule at all (`Both.loop` has none). A rule goes where the
  original has it (after the soft bits at `loop == 2`; after the decoder each pass), in each of the two runs; a rule that
  ends the as-built run early on a weak try costs nothing in airtime, since the weak form follows. Two things a rule must allow for on weak tries: there are up to 20 passes, and
  the decoder's sureness climbs more slowly and more steadily than as built (no late collapse), so "has stopped
  getting surer" thresholds tuned on the as-built loop will fire too early. The switch value `claim` is available
  from pass 0 and is a natural input to a rule.
- **Two-alphabet stream (`splice` track).** The change does not look at the alphabet: `x`, `before`, `now`, `prior`, `P`
  are per data symbol and per bit, whatever `M` is. With two alphabets in one try, compute `claim` over all soft bits
  of the try (as here) or per section; the 0.25 was set on 8 phases only and should be rechecked for 2 phases, whose
  soft bits claim more per bit at the same strength.
- **Padding.** `Both.loop` drops the `guess` (padding) branch of the original; all runs were `padding=False`. When
  merging, keep the original branch: the change touches only the switch, the pass count and line 227.
- **Rust (`native/rx/src/recv.rs`).** Not ported.
- **Work.** A weak try that fails costs a patient try plus the weak form (up to 20 passes and 4 more looks): about 3-4
  times a patient try. The weak form alone (`auto25`) measured 12 s a signal at -15 dB against 7 s patient and 4 s as
  shipped, and 18-23 s against 7-8 s on fading at -12 dB; `best` adds the patient's own work to that. Strong tries cost
  what patient costs.

## What it does not do

- It does not change the first look (known symbols only, as built). Budget's better first look (`kno3`) and a
  0.7 scaling of strong-signal beliefs were tried on top and added nothing (TRIALS.md, 00:02).
- It does not help from -9 dB up: there a symbol's own soft bits are most of what is known about it, and leaving
  them out costs 4-11%. A refit that leaves out only each interval's own samples was tried (`Loo`) and failed,
  because neighbouring samples share noise (TRIALS.md, 23:56).
- Known runs stay every 40 symbols. Every 80 gains 5-6% on white noise and loses up to 23% on `disturbed`.
