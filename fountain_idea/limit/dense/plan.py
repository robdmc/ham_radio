"""How long should the dense opening last? From the measured airtimes of 'dense throughout' and '8 phases throughout' on the SAME trials,
work out the airtime of a stream that is dense for T seconds and today's 8 phases after, assuming each part delivers at its own steady
pace (a trial that needs a_d s of dense stream or a_8 s of 8-phase stream needs T + a_8 * (1 - T / a_d) s of the mixed one, or a_d if
that is under T). No join loss, so this is the best a splice can do. Prints the paired comparison first.
Usage: plan.py [final.jsonl]"""
import sys, json
import numpy as np
f = sys.argv[1] if len(sys.argv) > 1 else "final.jsonl"; R = {}
for src in ("../bench_runs/baseline.jsonl", f):
    for l in open(src):
        d = json.loads(l)
        if d["seed0"] == 2000 and d["modem"] in ("8hs2-patient", "dense.modems:g22"): R[d["modem"] == "8hs2-patient", d["channel"], d["snr"]] = d
cells = sorted({k[1:] for k in R if not k[0] and (True, *k[1:]) in R}, key=lambda c: (("awgn", "measured", "moderate", "disturbed").index(c[0]), c[1])); TS = (.8, 1.0, 1.2, 1.4, 1.6, 1.9, 2.2, 2.6)
print(f"{'channel':10}{'dB':>4}{'trials':>7}{'8 phases s':>11}{'dense s':>9}{'bit/s 8':>8}{'dense':>7}{'change':>8}{'+-':>5}{'unread':>7}   dense for T s then 8 phases, change in rate %: " + " ".join(f"{t:>5}" for t in TS))
for ch, snr in cells:
    d, b = R[False, ch, snr], R[True, ch, snr]; n = min(d["trials"], b["trials"]); ad = np.array([t["airtime"] for t in d["each"][:n]]); a8 = np.array([t["airtime"] for t in b["each"][:n]]); assert [t["seed"] for t in d["each"][:n]] == [t["seed"] for t in b["each"][:n]]
    mix = lambda T: np.where(ad <= T, ad, T + a8 * (1 - T / ad)); boot = np.random.default_rng(0).integers(0, n, (2000, n)); se = np.std(a8[boot].mean(1) / ad[boot].mean(1)) * 100
    print(f"{ch:10}{snr:4.0f}{n:7}{a8.mean():11.2f}{ad.mean():9.2f}{1024 / a8.mean():8.0f}{1024 / ad.mean():7.0f}{100 * (a8.mean() / ad.mean() - 1):+7.1f}%{se:5.1f}{n - sum(t['read'] for t in d['each'][:n]):7}" + " " * 50 + " ".join(f"{100 * (a8.mean() / mix(T).mean() - 1):+5.1f}" for T in TS))
