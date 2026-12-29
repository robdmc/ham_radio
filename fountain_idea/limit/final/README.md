# The combined modem

`final/modem.py:Modem` is today's 8-tone modem with every adopted change behind a named switch. Results: `GRID.md`. Run from the project folder:

    uv run --with numba --with numpy --with scipy python limit/bench.py --modem final.modem:final --channel moderate --snr=-12 --trials 40 --seed0 2000

`plain` has no switch on and equals bench's `8hs2`; `patient` only lacks the old give-up rule and equals `8hs2-patient`; `final` has all adopted switches on, with the stream plan `opening`;
`final_weak` is the same receiver with the stream plan `splice`, better at -12 dB and below, no gain at 0 dB and above.
A switch's own name is a factory with that change alone on top of `patient`; `no_<switch>` is `final_weak` without it.

| switch | what it does | whose work |
|---|---|---|
| `rule` | gives a try up by what was heard at passes 1, 3 and 5 and by standstill, instead of by the first look | `limit/code/rules.py` |
| `passes` | up to 16 passes a try instead of 10 (20 in the weak-signal loop) | `limit/code` |
| `skip` | after a try that heard too little, skips those that cannot work yet; saves computing only (comes with `rule`) | `limit/code` |
| `dense` | a try every 2.5% of airtime instead of 5%; not in `final`, see `final_dense` (on `final_weak`) | `limit/code` |
| `weak` | weak-signal loop, used when the first look claims under 200 bit/s: 4 more path refinements, the path refitted only from what the decoder says of a symbol from elsewhere, feedback x 0.8 | `limit/iterate/fixed.py:auto25` |
| `parity` | new parity (rate 1/11) instead of repeats once the 5k coded bits are out; the stream before that is unchanged | `limit/code/lowcode.py`, variant `g11` |
| `splice` | the stream turns from 8 phases to 2 phases at 400 symbols/s after 4.5 s (`final35`: 3.5 s); the plan of `final_weak` | `limit/splice` |
| `opening` | the plan of `final`: 8 phases to 0.6 s, 4 phases to 4.5 s, both at 363.6 symbols/s through a 45-tap low-pass at the sender (about 0.9 dB peak over mean), then 2 phases unfiltered; the receiver is not told of the filter | `limit/dense/STREAM.md`, `b06_45` |

Turn times are for 128 bytes and scale with the message's length (fault found by `limit/referee`).

`rule`, `passes`, `skip`, `dense` and `weak` change only the receiver. `parity`, `splice` and `opening` change what is sent.

Alternatives, measured but not in `final`: `four35` (4 filtered phases to 3.5 s, then 2: better at 0 dB, worse at -12 dB), `final35` (turn at 3.5 s), `final_dense`
(a try every 2.5%), `final_twice` (iterate's two loops one after the other), `mid` (4 phases between the 8 and the 2). `final_dense` and `final_twice` are built on `final_weak`.

Files: `stream.py` and `turbo.py` are snapshots of `limit/splice/cpms.py` and of the code in `limit/code/lowcode.py`; `same.py` checks the switches against the tracks' own modems;
`tune.sh` runs the tuning seeds; `run.sh` and `queue.sh` add cells to `out/grid.jsonl`; `grid.py` rewrites `GRID.md`; `out/fresh.jsonl` holds cells on seeds 5000-5039, which chose nothing.
