"""Verdict table for one modem of this track: against the patient receiver and against the true-path receiver, seed by seed.
Sources: this track's limit/iterate/out/verdict.jsonl (bench format), limit/bench_runs/baseline.jsonl (8hs2-patient), limit/budget/run.jsonl
(variant "patient", and "known" = the receiver handed the true path). usage (ddata environment): pair3.py [modem]"""
import sys, json
import polars as pl
modem = sys.argv[1] if len(sys.argv) > 1 else "iterate.fixed:best"; L = "/Users/rob/rob/repos/ham_radio/fountain_idea/limit/"


def bench(path, want):
    out = []
    for line in open(path):
        r = json.loads(line)
        if r["seed0"] != 2000 or r["size"] != 128 or r["modem"] != want: continue
        out += [dict(channel=r["channel"], snr=float(r["snr"]), seed=e["seed"], airtime=e["airtime"], read=bool(e["read"] and not e["wrong"] and not e["false_claim"])) for e in r["each"]]
    return out


def budget(variant): d = pl.read_ndjson(L + "budget/run.jsonl").filter(pl.col("variant") == variant); return d.select("channel", "snr", "seed", "airtime", "read").to_dicts()


def frame(rows): return pl.DataFrame(rows, schema=dict(channel=pl.Utf8, snr=pl.Float64, seed=pl.Int64, airtime=pl.Float64, read=pl.Boolean)).unique(subset=["channel", "snr", "seed"], keep="first")


standin = [r for r in bench(L + "iterate/out/bench.jsonl", "iterate.fixed:auto25") if (r["channel"], r["snr"]) == ("awgn", -12.)] + [r for r in bench(L + "iterate/out/bench.jsonl", "iterate.fixed:auto") if (r["channel"], r["snr"]) == ("awgn", -15.)]
# white noise -12 and -15 dB were run under the names auto25 and auto (round 1): the same settings as best there (at -15 dB every try is weak under either switch)
both = bench(L + "iterate/out/verdict.jsonl", "iterate.both:best"); ran = sorted({(r["channel"], r["snr"]) for r in both})
# best = both.py since 00:38. Cells in `ran` were run with it; the others carry the weak-form-alone runs (named iterate.fixed:best before 00:38, auto25, auto), which bound best from above signal by signal
mine = frame((both + bench(L + "iterate/out/verdict.jsonl", modem) + standin) if modem == "iterate.fixed:best" else bench(L + "iterate/out/verdict.jsonl", modem)); print("cells run with both.py:", ran); pat = frame(bench(L + "bench_runs/baseline.jsonl", "8hs2-patient") + budget("patient") + bench(L + "iterate/out/verdict.jsonl", "8hs2-patient")); true = frame(budget("known"))
print(f"{modem}: {len(mine)} trials; patient {len(pat)}; true path {len(true)} (seeds 2000-2023 only). An unread trial keeps the airtime its runner gave it (bench: longest tried; budget: 40 s).")


def against(other, name):
    j = mine.join(other, on=["channel", "snr", "seed"], suffix="_o"); d = (pl.col("airtime_o") - pl.col("airtime"))
    return j.group_by(["channel", "snr"]).agg(**{f"n_{name}": pl.len(), f"unread_{name}": (~pl.col("read")).sum(), f"best_s_{name}": pl.col("airtime").mean(), f"{name}_s": pl.col("airtime_o").mean(),
                                                 f"saved_pct_{name}": d.mean() / pl.col("airtime_o").mean() * 100, f"se_pct_{name}": d.std() / pl.len().sqrt() / pl.col("airtime_o").mean() * 100})


order = {"awgn": 0, "measured": 1, "moderate": 2, "disturbed": 3}
t = against(pat, "pat").join(against(true, "true"), on=["channel", "snr"], how="full", coalesce=True).with_columns(o=pl.col("channel").replace_strict(order, default=9)).sort(["o", "snr"]).drop("o")
with pl.Config(tbl_rows=100, tbl_cols=20, tbl_width_chars=260, float_precision=2): print(t)
print("saved_pct: airtime saved against the other receiver, percent of its airtime (positive = best is quicker); se: paired standard error of that.")
