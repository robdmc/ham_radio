"""Round 3 verdict table: iterate.path:best against the integrator's `final` (limit/final/out/grid.jsonl) seed by seed, and both against `final` with the true symbols
given to its path fit (limit/iterate/out/truesym.jsonl, seeds 2000-2023). usage (ddata environment): pair4.py"""
import json
import polars as pl
L = "/Users/rob/rob/repos/ham_radio/fountain_idea/limit/"


def rows(path, want):
    out = []
    for line in open(path):
        r = json.loads(line)
        if r["seed0"] == 2000 and r["size"] == 128 and r["modem"] == want: out += [dict(channel=r["channel"], snr=float(r["snr"]), seed=e["seed"], airtime=e["airtime"], read=bool(e["read"])) for e in r["each"]]
    return pl.DataFrame(out, schema=dict(channel=pl.Utf8, snr=pl.Float64, seed=pl.Int64, airtime=pl.Float64, read=pl.Boolean)).unique(subset=["channel", "snr", "seed"], keep="last")


best, final, true = rows(L + "iterate/out/v3.jsonl", "iterate.path:best"), rows(L + "final/out/grid.jsonl", "final.modem:final"), rows(L + "iterate/out/truesym.jsonl", "iterate.path:genie")
d = pl.col("airtime_f") - pl.col("airtime")
a = best.join(final, on=["channel", "snr", "seed"], suffix="_f").group_by(["channel", "snr"]).agg(n=pl.len(), unread=(~pl.col("read")).sum(), best_s=pl.col("airtime").mean(), final_s=pl.col("airtime_f").mean(), saved_pct=d.mean() / pl.col("airtime_f").mean() * 100,
                                                                                                 se_pct=d.std() / pl.len().sqrt() / pl.col("airtime_f").mean() * 100, sooner=(d > 1e-9).sum(), later=(d < -1e-9).sum())
t = true.join(final, on=["channel", "snr", "seed"], suffix="_f").join(best, on=["channel", "snr", "seed"], how="left", suffix="_b").group_by(["channel", "snr"]).agg(n_true=pl.len(), true_s=pl.col("airtime").mean(), final_same=pl.col("airtime_f").mean(), best_same=pl.col("airtime_b").mean())
t = t.with_columns(final_behind_pct=(pl.col("final_same") / pl.col("true_s") - 1) * 100, best_behind_pct=(pl.col("best_same") / pl.col("true_s") - 1) * 100)
order = {"awgn": 0, "measured": 1, "moderate": 2, "disturbed": 3}
o = a.join(t, on=["channel", "snr"], how="full", coalesce=True).with_columns(o=pl.col("channel").replace_strict(order, default=9)).sort(["o", "snr"]).drop("o")
with pl.Config(tbl_rows=100, tbl_cols=20, tbl_width_chars=280, float_precision=2): print(o)
print("saved_pct: airtime best saves against final, percent, +- paired standard error; sooner / later: signals read sooner / later than final. *_behind_pct: airtime over the true-symbols receiver's, same signals.")
