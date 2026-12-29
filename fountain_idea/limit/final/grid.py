"""Writes GRID.md: the final grid on fresh seeds (out/last.jsonl, baselines included) on top, then the grid the choices were made on (seeds 2000-2039). python limit/final/grid.py"""
import json, sys, time
from pathlib import Path
import numpy as np
here = Path(__file__).parent; name = lambda r: r["modem"].split(":")[-1]
CHAN = ("awgn", "measured", "moderate", "disturbed", "quiet"); word = lambda c: "white" if c == "awgn" else c
RULE = [(c, s) for s in (-12., -6., 0., 6.) for c in CHAN[:4]]; CELLS = [("awgn", s) for s in (-15., -12., -9., -6., -3., 0., 6.)] + [(c, s) for c in CHAN[1:] for s in (-12., -6., 0., 6.)]


def load(*files, keep=lambda r: True, rename={}):
    """{(modem, channel, snr): record with its trials keyed by seed}; runs of one cell with different seeds are pooled, a later run of the same seed replaces an earlier one."""
    D = {}
    for f in files:
        if not Path(f).exists(): continue
        for r in map(json.loads, open(f)):
            if keep(r): D.setdefault((rename.get(name(r), name(r)), r["channel"], r["snr"]), dict(erg=100 * r["bps"] / r["pct_ergodic"], t={}))["t"].update({t["seed"]: t for t in r["each"]})
    return D


air = lambda r, k: np.array([r["t"][i]["airtime"] for i in k])


def change(r, b):
    """Paired change in airtime."""
    if not b: return "not run"
    k = sorted(set(r["t"]) & set(b["t"])); x, y = air(r, k), air(b, k); d = x - y; m = y.mean(); return f"{100 * d.mean() / m:+.1f}% ±{100 * d.std(ddof=1) / len(k) ** .5 / m:.1f} ({np.sum(d < -.01)}/{np.sum(d > .01)})"


def gain(r, b): k = sorted(set(r["t"]) & set(b["t"])); x, y = air(r, k), air(b, k); g = y.mean() / x.mean(); return 100 * (g - 1), 100 * np.std(y - g * x, ddof=1) / len(k) ** .5 / x.mean()


def rule(D, names):
    out = ["| modem | mean | worst | " + " | ".join(f"{word(c)} {s:+.0f}" for c, s in RULE) + " |", "|" + "---|" * 19]
    for n in names:
        g = [gain(D[n, c, s], D["8hs2-patient", c, s]) if (n, c, s) in D and ("8hs2-patient", c, s) in D else None for c, s in RULE]; h = np.array([q for q in g if q])
        if len(h): out.append(f"| `{n}` | {h[:, 0].mean():+.1f} ±{np.sqrt(np.sum(h[:, 1] ** 2)) / len(h):.1f} ({len(h)} cells) | {h[:, 0].min():+.1f} | " + " | ".join(f"{q[0]:+.1f} ±{q[1]:.1f}" if q else "" for q in g) + " |")
    return out


def table(D, n):
    out = ["| cell | airtime | bit/s | % of ergodic Shannon | airtime against 8hs2 | against 8hs2-patient | read | wrong | work a trial (8hs2's) |", "|---|---|---|---|---|---|---|---|---|"]
    for c, s in CELLS:
        r, b = D.get((n, c, s)), D.get(("8hs2", c, s))
        if not r: continue
        t = list(r["t"].values()); a = np.mean([q["airtime"] for q in t]); w = np.mean([q["work"] for q in t]); w0 = np.mean([q["work"] for q in b["t"].values()]) if b else float("nan")
        out.append(f"| {word(c)} {s:.0f} dB | {a:.2f} s | {1024 / a:.0f} | {100 * 1024 / a / r['erg']:.1f} | {change(r, b)} | {change(r, D.get(('8hs2-patient', c, s)))} | {sum(q['read'] for q in t)}/{len(t)} | {sum(q['wrong'] for q in t) + sum(q['false_claim'] for q in t)} | {w:.1f} ({w0:.1f}) s |")
    return out


MODEMS = ("final", "final_turbo", "final_open"); F = load(here / "out/last.jsonl"); seeds = sorted({i for r in F.values() for i in r["t"]})
O = load(here.parent / "bench_runs/baseline.jsonl", here / "out/grid.jsonl", here.parent / "nonbin/out/grid.jsonl", here / "out/every60.jsonl", here / "out/opening10.jsonl", keep=lambda r: 2000 <= r["seed0"] < 2040 and r["trials"] >= 8, rename={"nb_const": "opening of 20, nonbin's bars", "final10": "opening of 10"})
out = ["# What the combined modem is worth", "", f"Written by `limit/final/grid.py`, {time.strftime('%Y-%m-%d %H:%M')}. `limit/bench.py`, 128 bytes, no padding, peak power 1, SNR in 3 kHz. Bit/s counts the 1024 message bits over all airtime.",
       "Every comparison is paired trial by trial (same message, path and noise). `8hs2` is the modem as built, `8hs2-patient` the same with its give-up rule off. ± is one standard error; in brackets, trials shorter / longer.",
       "Wrong: wrong messages plus claimed airtimes that failed when decoded again. Work: processor seconds a trial from the Shannon airtime on, on a shared machine, so rough."]
if F:
    out += ["", f"# The final grid, 2026-12-29, fresh signals (seeds {seeds[0]}-{seeds[-1]}, used by no track before)", "", "Percent gain in bit/s over `8hs2-patient`, the rule's 16 cells:", ""] + rule(F, MODEMS)
    for n in MODEMS:
        if any(k[0] == n for k in F): out += ["", f"## `{n}`, fresh signals", ""] + table(F, n)
out += ["", "# The grid the choices were made on (seeds 2000-2039)", "", "Not fresh: plans, code and known symbols were picked on these. The 64-valued code as nonbin ran it, and the variations of its known symbols (`final_thin`: runs every 60, not adopted because blind finding suffers):", ""] + rule(O, ("opening of 20, nonbin's bars", "opening of 10", "final_thin", "final_turbo", "final_open"))
out += ["", "Taking one change out of `final_turbo`:", ""]
for n in ("no_weak", "no_splice", "no_parity"):
    for c, s in CELLS:
        if (n, c, s) in O: out.append(f"- `{n}`, {word(c)} {s:.0f} dB: {change(O[n, c, s], O['8hs2-patient', c, s])} against patient, `final_turbo` {change(O['final_turbo', c, s], O['8hs2-patient', c, s])}")
(here / "GRID.md").write_text("\n".join(out) + "\n"); print("\n".join(out))
