# The combined modem

`final/modem.py:Modem` is today's 8-tone modem with every adopted change behind a named switch. Results: `GRID.md`. Run from the project folder:

    uv run --with numba --with numpy --with scipy python limit/bench.py --modem final.modem:final --channel moderate --snr=-12 --trials 40 --seed0 2000

`plain` has no switch on and equals bench's `8hs2`; `patient` only lacks the old give-up rule and equals `8hs2-patient`; `final` has all adopted switches on.
A switch's own name is a factory with that change alone on top of `patient`; `no_<switch>` is `final` without it.

| switch | what it does | whose work |
|---|---|---|
| `rule` | gives a try up by what was heard at passes 1, 3 and 5 and by standstill, instead of by the first look | `limit/code/rules.py` |
| `passes` | up to 16 passes a try instead of 10 (20 in the weak-signal loop) | `limit/code` |
| `skip` | after a try that heard too little, skips those that cannot work yet; saves computing only (comes with `rule`) | `limit/code` |
| `dense` | a try every 2.5% of airtime instead of 5%; not in `final`, see `final_dense` | `limit/code` |
| `weak` | weak-signal loop, used when the first look claims under 200 bit/s: 4 more path refinements, the path refitted only from what the decoder says of a symbol from elsewhere, feedback x 0.8 | `limit/iterate/fixed.py:auto25` |
| `parity` | new parity (rate 1/11) instead of repeats once the 5k coded bits are out; the stream before that is unchanged | `limit/code/lowcode.py`, variant `g11` |
| `splice` | the stream turns from 8 phases to 2 phases at 400 symbols/s after 4.5 s (`final35`: 3.5 s) | `limit/splice` |

`rule`, `passes`, `skip`, `dense` and `weak` change only the receiver. `parity` and `splice` change what is sent.

Alternatives, measured but not in `final`: `four35` (4 filtered phases to 3.5 s, then 2: better at 0 dB, worse at -12 dB), `final35` (turn at 3.5 s), `final_dense`
(a try every 2.5%), `final_twice` (iterate's two loops one after the other), `mid` (4 phases between the 8 and the 2). The three-part stream of `limit/dense/stream3.py` runs on this module but lives there.

Files: `stream.py` and `turbo.py` are snapshots of `limit/splice/cpms.py` and of the code in `limit/code/lowcode.py`; `same.py` checks the switches against the tracks' own modems;
`tune.sh` runs the tuning seeds; `run.sh` adds cells to `out/grid.jsonl`; `grid.py` rewrites `GRID.md`; `out/fresh.jsonl` holds cells on seeds 5000-5039, which chose nothing.
