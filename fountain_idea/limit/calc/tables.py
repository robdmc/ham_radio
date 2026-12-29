"""Markdown tables for RESULTS.md from final.jsonl (constant-power and filtered shapes, fresh seeds), linear.json and peakcap.json."""
import json, re
import numpy as np
from engine import SNRS, shannon
PULSE = {"hs": "half sine", "rc": "raised cosine", "rec": "rectangular", "gauss": "Gaussian"}
LIN = [("4 phases offset", .75), ("4 phases pi/4", .35), ("8 phases", .35), ("16 phases", .35), ("16 rings 4+12", .35), ("16 square", .35), ("32 rings 4+12+16", .35), ("32 rings 4+12+16", .1), ("64 square", .1)]


def plain(n):
    if n.startswith("today"): return "TODAY 8hs2: 8 phases, step 1/8, half sine x2, 266.67/s"
    m = re.match(r"(\d+)ph h=(\d+)/(\d+) (\d)([a-z]+)([\d.]*)(.*)", n); M, a, b, L, k, bt, rest = m.groups(); s = f"{M} phases, step {a}/{b}, {PULSE[k]}{' BT ' + bt if bt else ''} x{L}"
    f = re.match(r" \+ filter (\d) sym, cut ([\d.]+)", rest); return s + (f", then {f.group(1)}-symbol filter cut {f.group(2)}" if f else "")


def hist(n):
    if n.startswith("today"): return 512
    m = re.match(r"(\d+)ph h=(\d+)/(\d+) (\d)", n); M, a, b, L = map(int, m.groups()); f = re.search(r"filter (\d)", n); return b * M ** (L + (int(f.group(1)) if f else 0))


rows = []
for l in open("final.jsonl"):
    d = json.loads(l); r = np.array(d["rates"]); Rs = d["Rs"]
    rows.append(dict(key=d["name"], name=plain(d["name"]), fam="filtered" if "filter" in d["name"] else "constant", Rs=Rs, wd=d["wd"] * Rs, wt=d["wt"] * Rs, papr=d["papr"], whole=r[:, 1] * Rs, bits=np.fmax(r[:, 3], r[:, 5]) * Rs, hist=hist(d["name"]), n=d["n"]))
for d in json.load(open("linear.json")):
    if (d["name"], d["alpha"]) in LIN:
        rows.append(dict(key=d["name"], name=f"linear: {d['name']}, roll-off {d['alpha']}", fam="linear", Rs=d["Rs"], wd=d["wd"] * d["Rs"], wt=d["wt"] * d["Rs"], papr=d["papr"], whole=np.array(d["whole"]), bits=np.array(d["bits"]), hist=0, n=0))
first = rows[0]; rows = [first] + sorted(rows[1:], key=lambda r: ({"constant": 0, "filtered": 1, "linear": 2}[r["fam"]], int(re.match(r"(\d+)", r["key"]).group(1)) if r["fam"] != "linear" else 0, r["hist"], r["name"]))
pk = json.load(open("peakcap.json")); sh = shannon(np.array(SNRS)); peak = np.array([p["peak"] for p in pk]); today = rows[0]; hdr = " | ".join(f"{s:+d}" if s else "0" for s in SNRS)
db = lambda s: f"{s:+d}" if s else "0"
cell = lambda w, b: f"{w:.0f}" + (f" ({b:.0f})" if np.isfinite(b) and b < .985 * w and w - b > 1 else "")
print("| shape | " + hdr + " |\n|---|" + "---|" * len(SNRS))
print("| *Shannon, 500 Hz, mean = peak* | " + " | ".join(f"*{v:.0f}*" for v in sh) + " |"); print("| *peak-limited reference* | " + " | ".join(f"*{v:.0f}*" for v in peak) + " |")
for r in rows: print(f"| {r['name']} | " + " | ".join(cell(w, b) for w, b in zip(r["whole"], r["bits"])) + " |")
print("\n| shape | symbols/s | width by density / by total power, Hz | peak over mean, dB | histories per symbol | symbols run |\n|---|---|---|---|---|---|")
for r in rows: print(f"| {r['name']} | {r['Rs']:.1f} | {r['wd']:.0f} / {r['wt']:.0f} | {r['papr']:.2f} | {r['hist'] or 'none (no memory)'} | {r['n'] or 'exact'} |")
print("\n| SNR in 3 kHz | Shannon | today, whole (bits) | best as a whole | bit/s | % of Shannon | % of peak-limited ref | gain over today | best constant-power | bit/s | gain |\n|---|---|---|---|---|---|---|---|---|---|---|")
for i, s in enumerate(SNRS):
    b = max(rows, key=lambda r: r["whole"][i]); c = max((r for r in rows if r["fam"] == "constant"), key=lambda r: r["whole"][i]); t = today["whole"][i]
    print(f"| {db(s)} dB | {sh[i]:.0f} | {t:.0f} ({today['bits'][i]:.0f}) | {b['name']} | {b['whole'][i]:.0f} | {100 * b['whole'][i] / sh[i]:.0f}% | {100 * b['whole'][i] / peak[i]:.0f}% | {100 * (b['whole'][i] / t - 1):+.0f}% | {c['name']} | {c['whole'][i]:.0f} | {100 * (c['whole'][i] / t - 1):+.0f}% |")
print("\n| SNR in 3 kHz | today, one bit at a time | best one bit at a time | bit/s | % of Shannon | gain over today's bits | its whole |\n|---|---|---|---|---|---|---|")
for i, s in enumerate(SNRS):
    b = max(rows, key=lambda r: np.nan_to_num(r["bits"][i])); t = today["bits"][i]; print(f"| {db(s)} dB | {t:.0f} | {b['name']} | {b['bits'][i]:.0f} | {100 * b['bits'][i] / sh[i]:.0f}% | {100 * (b['bits'][i] / t - 1):+.0f}% | {b['whole'][i]:.0f} |")
