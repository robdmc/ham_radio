"""Checks that each piece still does what its track's own version does: airtimes of pairs that must agree, on benchmark signals. python limit/final/same.py [first pair to check]"""
import sys; sys.path[:0] = ["limit", "limit/code"]
import bench
for a, b, ch, snr in list((("8hs2", "final.modem:plain", "disturbed", -12), ("8hs2-patient", "final.modem:patient", "awgn", -12), ("splice.modems:t35", "final.modem:splice35", "measured", -12), ("dense.modems:g22p4", "final.modem:four99", "awgn", -6), ("dense.stream3:b06_45", "final.modem:final", "moderate", -6), ("dense.stream3:b06_45", "final.modem:final", "awgn", 6)))[int(sys.argv[1]) if len(sys.argv) > 1 else 0:]:
    r = [bench.run(m, ch, snr, 4, seed0=2000, jobs=1) for m in (a, b)]; print(a, b, ch, snr, *([round(t["airtime"], 3) for t in q["each"]] for q in r), "SAME" if all(abs(x["airtime"] - y["airtime"]) < 1e-6 for x, y in zip(*(q["each"] for q in r))) else "DIFFERENT", flush=True)
