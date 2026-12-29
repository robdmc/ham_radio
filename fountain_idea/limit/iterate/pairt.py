"""Tuning runs paired seed by seed: every modem in a bench-format file against one reference modem. usage (ddata environment): pairt.py FILE REFERENCE [SEED0=1000]"""
import sys, json
import polars as pl
f, ref = sys.argv[1], sys.argv[2]; seed0 = int(sys.argv[3]) if len(sys.argv) > 3 else 1000; out = []
for line in open(f):
    r = json.loads(line)
    if r["seed0"] == seed0: out += [dict(modem=r["modem"], channel=r["channel"], snr=float(r["snr"]), seed=e["seed"], airtime=e["airtime"], work=e.get("work", 0.)) for e in r["each"]]
d = pl.DataFrame(out).unique(subset=["modem", "channel", "snr", "seed"], keep="last"); j = d.join(d.filter(pl.col("modem") == ref), on=["channel", "snr", "seed"], suffix="_ref").filter(pl.col("modem") != ref); x = pl.col("airtime_ref") - pl.col("airtime")
t = j.group_by(["channel", "snr", "modem"]).agg(n=pl.len(), airtime=pl.col("airtime").mean(), ref_airtime=pl.col("airtime_ref").mean(), saved_pct=x.mean() / pl.col("airtime_ref").mean() * 100, se_pct=x.std() / pl.len().sqrt() / pl.col("airtime_ref").mean() * 100,
                                               sooner=(x > 1e-9).sum(), later=(x < -1e-9).sum(), work=pl.col("work").mean(), ref_work=pl.col("work_ref").mean()).sort(["channel", "snr", "modem"])
with pl.Config(tbl_rows=100, tbl_cols=20, tbl_width_chars=250, float_precision=2): print(t)
