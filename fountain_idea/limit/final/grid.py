"""Writes GRID.md from out/grid.jsonl and ../bench_runs/baseline.jsonl, paired trial by trial. The last run of a cell counts. python limit/final/grid.py [ROUND]"""
import json, sys, time
from pathlib import Path
import numpy as np
here = Path(__file__).parent; L = {}
for f in (here.parent / "bench_runs/baseline.jsonl", here / "out/grid.jsonl"):
    for r in map(json.loads, open(f)):
        if r["trials"] == 40 and r["seed0"] == 2000: L[r["modem"].split(":")[-1], r["channel"], r["snr"]] = r
CELLS = [("awgn", s) for s in (-15., -12., -9., -6., -3., 0.)] + [(c, s) for c in ("measured", "moderate", "disturbed", "quiet") for s in (-12., -6., 0.)]


def against(r, b):
    if not b: return "not run"
    x, y = ({t["seed"]: t["airtime"] for t in q["each"]} for q in (r, b)); d = np.array([x[k] - y[k] for k in y]); m = b["mean"]
    return f"{100 * d.mean() / m:+.1f}% ±{100 * d.std(ddof=1) / len(d) ** .5 / m:.1f} ({np.sum(d < -.01)}/{np.sum(d > .01)})"


out = ["# What the combined modem is worth", "", f"Written by `limit/final/grid.py`, {time.strftime('%Y-%m-%d %H:%M')}. `limit/bench.py`, 40 trials a cell, seeds 2000-2039, 128 bytes, no padding. Bit/s counts the 1024 message bits over all airtime.",
       "Change in airtime, ± standard error, trial by trial against today's modem as built (`8hs2`) and with its give-up rule off (`8hs2-patient`); in brackets trials shorter / longer. Work: seconds of processor time a trial on a shared machine, from the Shannon airtime on; rough."]
for name in sorted({k[0] for k in L} - {"8hs2", "8hs2-patient"}, key=lambda n: (("final four35 final_dense final35 " + n).split().index(n), n)):
    out += ["", f"## `{name}`", "", "| cell | airtime | bit/s | % of ergodic Shannon | against 8hs2 | against 8hs2-patient | read | work, 8hs2's |", "|---|---|---|---|---|---|---|---|"]
    for c, s in CELLS:
        r = L.get((name, c, s))
        if r: b = L.get(("8hs2", c, s)); out.append(f"| {'white noise' if c == 'awgn' else c} {s:.0f} dB | {r['mean']:.2f} s | {r['bps']:.0f} | {r['pct_ergodic']:.1f} | {against(r, b)} | {against(r, L.get(('8hs2-patient', c, s)))} | {r['read']}/40{', %d wrong' % r['wrong'] if r['wrong'] else ''} | {r['work']:.1f}, {b['work']:.1f} s |")
F = {(r["modem"].split(":")[-1], r["channel"], r["snr"]): r for r in map(json.loads, open(here / "out/fresh.jsonl"))}      # seeds 5000-5039, never used to choose anything
out += ["", "## `final` on fresh signals (seeds 5000-5039)", "", "| cell | final | 8hs2-patient | change |", "|---|---|---|---|"] + [f"| {'white noise' if c == 'awgn' else c} {s:.0f} dB | {r['mean']:.2f} s | {F['8hs2-patient', c, s]['mean']:.2f} s | {against(r, F['8hs2-patient', c, s])} |" for (n, c, s), r in F.items() if n == "final" and ("8hs2-patient", c, s) in F]
(here / "GRID.md").write_text("\n".join(out) + "\n"); print("\n".join(out))
