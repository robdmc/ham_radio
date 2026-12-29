# For the 64-valued code (round 6): nothing to change

`limit/nonbin/modem.py:loop_nb` stays as it is. Its two scalings were measured against the truth and are off by more
than 10% in places (TRIALS.md 03:30), but correcting them does not shorten airtime (TRIALS.md 03:46), so there is no
change to copy and no message was sent to the integrator.

- Into the code (the power 0.3-1.0, in tenths, that makes the checks most likely): right to under 10% for the first
  three passes at -12 dB; 25-33% too high from pass 4 on in tries that go on failing; 11% too low at pass 1 at -6 dB.
- Back to the search (power 0.8 in the weak-signal loop, 1.0 in the plain loop): too small at pass 1 of the weak-signal
  loop (best 0.9-1.1), right at passes 2-3, too large from pass 4 on in tries that do not read (best 0.67 falling to 0.5;
  in the plain loop best 0.87 falling to 0.64).
- The path refit keeps the rule: in the weak-signal loop `P` is the marginal of `nbc.spread(post, ll, ...)`, the code
  symbol's posterior less the unit's own likelihood, so no symbol of a pair is refitted from its own evidence.

What was tried, all in `limit/iterate/nbh.py` (a line-for-line copy of `loop_nb` on a snapshot, `limit/iterate/nsnap/`,
with the scalings as settings and a probe): per-pass schedules for the power going back (`bweak`, `bplain`), a finer
choice of the power going in (`ingrid`), and a late multiplier on it (`insched`). Factories `v1`-`v5`; `iterate.nbh:nb`
reproduces `nonbin.modem:nb` signal for signal. None gained one standard error on 16 paired tuning signals a cell; the
finer choice and the late multiplier lost 0.5-1.2% at -6 and 0 dB.

---

# Round 5 (residual path error as a search state): nothing to merge

`limit/iterate/resid.py` holds `search_r` (the search of `limit/final/stream.py` with an extra state for one common
complex factor on the fitted path) and `grid` (its levels and moves). It is called only by the test script
`residtest.py`; no receiver uses it and there is no factory `iterate.resid:best`. On the go / no-go test it
recovered 0-2% of the gap between the fitted path and the true-symbols fit on moderate and measured paths at
-12 dB, where the bar was a third (TRIALS.md 03:23). `final_weak` stands as it is.

---

# Round 4 (`iterate.sure:best`): nothing to merge

`iterate.sure:best` is the integrator's `final_weak`, unchanged (`limit/iterate/sure.py`: `best = make(0.)`, i.e.
`path.Path(size, 40., **FINAL_WEAK)` with every switch of `Path` off, which runs `fsnap.modem.Modem` as it is).
Both round-4 ideas were tried on tuning seeds and neither moved airtime by one standard error, so no verdict
trials were spent and there is no change to carry into `limit/final/modem.py` or `limit/nonbin/modem.py`.

What exists, for the record, and stays OFF:

- `Path.listen`, switch `sure=k` (and `surew` seconds): the search is given the fitted path times
  `max(0, 1 - k W V / g) / W` and its `doubt` times the same factor, with `g` the fitted strength at the sample
  (`strength`, optionally smoothed over +-`surew` s), `V` the receiver's own `doubt` there and
  `W = mean g / (mean g + mean V)`. Five lines after `doubt` is computed; nothing else in the look changes.
- `Path.loop`, setting `damp` (feedback factor of the weak-signal loop; `final_weak` uses 0.8).
- `fsnap/stream.py` differs from `limit/final/stream.py` by one assignment (`self.lastH = H` at the end of
  `Cpm.listen`), which keeps the fitted path for the measuring scripts and changes no result.

Tuning factories in `sure.py`: `k10 k15 k20 k25` (`sure` = 1 to 2.5), `k20w5` (`sure=2`, smoothed 0.5 s), `d6`
(`damp=.6`), `k20w5d6`. Measuring scripts: `stretch.py`, `stretch2.py`, `endloop.py`, `pairt.py`. Results: TRIALS.md, 03:07 on.

The rest of this file describes round 3's `iterate.path:best`, which is unaffected.

---

# `iterate.path:best` (round 3): what differs from `limit/final/modem.py`, and where

`best` sends exactly what the integrator's `final` sends (same stream, code, known symbols) and makes every try
exactly as `final` makes it first. Only when that try does not read is the try made a second time with three
changes to the path fit. So no signal is read later than `final` reads it; the tries fall at the same airtimes,
because what `final` heard still decides which tries are skipped.

Nothing in `limit/final/` was edited. `limit/iterate/fsnap/` is a copy of `limit/final/{modem,stream,turbo}.py`
(three import lines changed). `modem.py` is the version of 01:52 on 2026-12-29, in which `final` is the stream with the
filtered 8-phase opening and 4-phase body, and `final_weak` is what `final` was until then; `stream.py` and `turbo.py`
have not changed since 23:54. `limit/iterate/path.py:Path` subclasses `fsnap.modem.Modem`.

| factory | built on | checked against the grid |
|---|---|---|
| `iterate.path:best` | `final` (01:52): `8hs22` to 0.6 s, `4hs22` to 4.5 s, then `2rc3s` | `iterate.path:final`, see TRIALS.md |
| `iterate.path:best_weak` | `final_weak` (= `final` of 00:57): `8hs2` to 4.5 s, then `2rc3` | moderate 0 dB, 40 signals, none differ |

Run: `uv run --with numba --with numpy --with scipy python limit/bench.py --modem iterate.path:best ...`

Settings: `Path(size, 40., **FINAL, kno=3, adapt=True, after=True, nda=2, lags=(0, 1, 2), ndaw=.5)`, `FINAL` being the
integrator's own settings for that stream (rule ladder, 16 passes, skip 4, weak 200, parity g11, and the plan).

## The second try: three changes, all in the path fit

### 1. The known-symbols fit is made three times before anything else (`kno=3`), in `begin`

`stream.py Cpm.begin` fits the path once to the known symbols, starting from "noise = signal = half of what
arrives, power spread evenly over the five copies". `Path.begin` calls the same `listen(z, P, prior, state, False)`
twice more with the state it returned, so the fit that the search uses was made with the noise level and the power
per copy the first fit found. (The budget track's `kno3`.) Then the two refinements from guesses, as in `final`.

### 2. The fading rate the fit expects is chosen per try from the known runs (`adapt=True`), in `begin`

`explore/gmsk.py fit_path` expects each copy to fade as `ALIKE` says (0.25 Hz and 0.8 Hz parts). `path.py drift(K, h, f)`
is `gmsk.drift` with both rates multiplied by `f`; `path.py fit2(..., f=)` is `fit_path` using it.
After the three known-symbols fits, `Path.rates` scores `f` in (0.15, 0.3, 0.6, 1): the path is fitted to every other
known run and its squared error, in units of the noise, is summed over the runs left out, both ways round. The lowest
score wins if it beats `f = 1` by more than 3 (`margin`); then two more known-symbols fits are made with it, and every
later fit of the try uses it (`self.stiff`). Rates faster than built are not offered: on `disturbed` they improved the
first look and cost 3% of airtime.

### 3. The 2-phase samples multiplied by themselves give the fit more equations (`nda=2`), in `listen`

For a 2-phase part the mean of `s[m] * s[m + u]` over the data is not zero (`path.py rho`: 0.39-0.61 for u = 0, 1; for
8 phases 0.005), and noise adds nothing to the mean of `z[m] * z[m + u]`, whatever its colour. So for every sample of
a 2-phase part whose symbol is not known, and u = 0, 1, 2 (`lags`):

    z[m] * z[m + u]  ~  sum over copies d, e of  H[d] * H[e] * R[d, e],     R[d, e] = turn * turn * rho[position, u + d - e]

`Path.products` makes that linear about the path `H` in hand (`A2 . H ~ z z + H R H`), with weight
`ndaw * sqrt(var[m] var[m + u]) / ((4 or 2) P noise + (2 or 1) noise^2 + P^2)` (P: fitted power; `var`: how unknown the
symbol is, so known symbols add nothing twice). `path.py gather2` is `gmsk._gather` taking these further equations;
`Path.listen` fits as built, then twice more with them (`nda=2`). The rest of `listen` is `stream.py Cpm.listen`
unchanged (noise, doubt, one search per part).

`Path.listen` falls back to the original `listen` whenever none of this applies (no 2-phase samples wanted, `f = 1`),
and the second try is skipped altogether when it would differ from `final`'s only by the repeated first fit
(`self.same`: rate chosen is 1 and the try holds no 2-phase symbols).

## Where to find each piece in `limit/iterate/path.py`

| piece | function | replaces / extends |
|---|---|---|
| second try, final's first | `Path.attempt` | `Modem.attempt` |
| three known-symbols fits, rate choice | `Path.begin`, `Path.rates` | `Cpm.begin` |
| fit with a rate factor and further equations | `drift`, `gather2`, `fit2` | `gmsk.drift`, `gmsk._gather`, `gmsk.fit_path` |
| squares of 2-phase samples | `rho`, `Path.products` | new |
| the fit inside a look | `Path.listen` | `Cpm.listen` (same lines after the fit) |

Switches of `Path` that are OFF in `best` (trials that lost or measuring tools; TRIALS.md 01:24-01:33): `genie`,
`pre`, `trust`, `modes`, `stiff` (fixed rate), `more`, `own2`, and `Path.loop` (used only by `more` / `own2`).

## For merging into `limit/final/modem.py`

- Put the three changes behind one switch and keep the second-try form (`after`): it is what makes the result
  never later than `final`. Work: every failed try is made twice (measured on `final_weak`: 9 s a signal against 3.3 s
  on white noise at -12 dB, 11 s against 4.9 s on moderate -12 dB, 5-6 s against 3 s at -6 dB). To save that, the
  changes alone (`iterate.path:t_adapt`) measured the same airtime as `best_weak` on the one tuning cell where both
  ran (white -12 dB, 7.63 s), but are not guaranteed.
- Change 3 acts only on parts with 2 phases (`rho(kind)` is computed for whatever 2-phase kind the plan names:
  `2rc3`, `2rc3s`). For 4 and 8 phases the mean of the squares is nil and nothing is added. If a 2-phase part were ever
  filtered at the sender, `rho` would have to be computed from the filtered signal. Changes 1 and 2 do not look at the
  alphabet.
- The snapshot must be refreshed whenever `final` changes: `best` is "never later than the `final` of 01:52".
- Round 2's change (two loops on a weak try) is already in `final` as `weak` (and `twice`, off); nothing of it is
  repeated here.
