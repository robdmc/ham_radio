"""Pair this track's benchmark trials with the baseline's, seed by seed: mean airtime of each on the seeds both ran, the gain in bit/s, and the
standard error of the paired difference. usage (ddata environment): pair.py limit/bench_runs/baseline.jsonl limit/iterate/out/bench.jsonl [seed0]"""
import sys, json
import polars as pl
base, mine = sys.argv[1], sys.argv[2]; seed0 = int(sys.argv[3]) if len(sys.argv) > 3 else 2000


def rows(path):
    out = []
    for line in open(path):
        r = json.loads(line)
        if r["seed0"] != seed0 or r["size"] != 128: continue
        for e in r["each"]: out.append(dict(modem=r["modem"], channel=r["channel"], snr=r["snr"], seed=e["seed"], airtime=e["airtime"], read=e["read"] and not e["wrong"] and not e["false_claim"], work=e.get("work")))
    return pl.DataFrame(out).unique(subset=["modem", "channel", "snr", "seed"], keep="last")


b, m = rows(base), rows(mine); print(f"baseline rows {len(b)} ({b['modem'].unique().to_list()}), this track's rows {len(m)} ({m['modem'].unique().to_list()}); seed0 {seed0}; an unread trial keeps the airtime the benchmark gave it")
for ref in sorted(b["modem"].unique().to_list()):
    j = m.join(b.filter(pl.col("modem") == ref), on=["channel", "snr", "seed"], suffix="_base")
    t = (j.group_by(["modem", "channel", "snr"]).agg(n=pl.len(), read=pl.col("read").sum(), read_base=pl.col("read_base").sum(), airtime=pl.col("airtime").mean(), airtime_base=pl.col("airtime_base").mean(),
                                                     se_diff=(pl.col("airtime") - pl.col("airtime_base")).std() / pl.len().sqrt(), work=pl.col("work").mean(), work_base=pl.col("work_base").mean())
         .with_columns(bps=(1024 / pl.col("airtime")).round(0), bps_base=(1024 / pl.col("airtime_base")).round(0), gain_pct=((pl.col("airtime_base") / pl.col("airtime") - 1) * 100).round(1)).sort(["channel", "snr", "modem"]))
    with pl.Config(tbl_rows=100, tbl_cols=20, tbl_width_chars=250, float_precision=2): print(f"against {ref}:"); print(t)
