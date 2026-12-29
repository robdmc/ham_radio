"""Round 3 verdict table, seed by seed. usage (ddata environment): pair4.py [weak]
  (no argument)  iterate.path:best (out/v4.jsonl) against the integrator's `final` of 01:52 (limit/final/out/grid.jsonl, final.modem:final); true symbols: out/truesym4.jsonl
  weak           iterate.path:best_weak (the rows named iterate.path:best in out/v3.jsonl) against `final_weak`, which was `final` until 01:52 (final.modem:final_weak); true symbols: out/truesym.jsonl
Both receivers are also set against the same `final` with the true symbols given to its path fit (seeds 2000-2023)."""
import json, sys
import polars as pl
L = "/Users/rob/rob/repos/ham_radio/fountain_idea/limit/"


def rows(path, want):
    import os
    out = []
    for line in (open(path) if os.path.exists(path) else []):
        r = json.loads(line)
        if r["seed0"] == 2000 and r.get("size", 128) == 128 and r["modem"] == want: out += [dict(channel=r["channel"], snr=float(r["snr"]), seed=e["seed"], airtime=e["airtime"], read=bool(e["read"])) for e in r["each"]]
    return pl.DataFrame(out, schema=dict(channel=pl.Utf8, snr=pl.Float64, seed=pl.Int64, airtime=pl.Float64, read=pl.Boolean)).unique(subset=["channel", "snr", "seed"], keep="last")


weak = "weak" in sys.argv
best, final, true = rows(L + ("iterate/out/v3.jsonl" if weak else "iterate/out/v4.jsonl"), "iterate.path:best"), rows(L + "final/out/grid.jsonl", "final.modem:final_weak" if weak else "final.modem:final"), rows(L + ("iterate/out/truesym.jsonl" if weak else "iterate/out/truesym4.jsonl"), "iterate.path:genie")
d = pl.col("airtime_f") - pl.col("airtime")
a = best.join(final, on=["channel", "snr", "seed"], suffix="_f").group_by(["channel", "snr"]).agg(n=pl.len(), unread=(~pl.col("read")).sum(), best_s=pl.col("airtime").mean(), final_s=pl.col("airtime_f").mean(), saved_pct=d.mean() / pl.col("airtime_f").mean() * 100,
                                                                                                 se_pct=d.std() / pl.len().sqrt() / pl.col("airtime_f").mean() * 100, sooner=(d > 1e-9).sum(), later=(d < -1e-9).sum())
t = true.join(final, on=["channel", "snr", "seed"], suffix="_f").join(best, on=["channel", "snr", "seed"], how="left", suffix="_b").group_by(["channel", "snr"]).agg(n_true=pl.len(), true_s=pl.col("airtime").mean(), final_same=pl.col("airtime_f").mean(), best_same=pl.col("airtime_b").mean())
t = t.with_columns(final_behind_pct=(pl.col("final_same") / pl.col("true_s") - 1) * 100, best_behind_pct=(pl.col("best_same") / pl.col("true_s") - 1) * 100)
order = {"awgn": 0, "measured": 1, "moderate": 2, "disturbed": 3}
o = a.join(t, on=["channel", "snr"], how="full", coalesce=True).with_columns(o=pl.col("channel").replace_strict(order, default=9)).sort(["o", "snr"]).drop("o")
with pl.Config(tbl_rows=100, tbl_cols=20, tbl_width_chars=280, float_precision=2): print(o)
print("saved_pct: airtime best saves against final, percent, +- paired standard error; sooner / later: signals read sooner / later than final. *_behind_pct: airtime over the true-symbols receiver's, same signals.")
