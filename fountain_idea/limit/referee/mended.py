"""The live limit/final/ after the turn-time mend, on the size trials of out/size.jsonl (white noise, seeds 9000-9007)."""
import sys, json; sys.path.insert(0, "limit"); from concurrent.futures import ProcessPoolExecutor; import bench
old = {(r["size"], r["snr"], r["modem"], r["seed"]): r["airtime"] for r in map(json.loads, open("limit/referee/out/size.jsonl"))}; C = [(z, s) for z, s in ((512, 0), (512, -6), (32, -12), (32, -6))]
if __name__ == "__main__":
    with ProcessPoolExecutor(2) as pool:
        for name in ("final_weak", "final"):
            for z, s in C:
                T = list(pool.map(bench.trial, [("final.modem:" + name, "awgn", s, i, None, z, True) for i in range(9000, 9008)])); a = [t["airtime"] for t in T]; g = lambda m: [old[z, s, m, i] for i in range(9000, 9008)]; p = g("patient")
                print(f"{name} {z} bytes {s} dB: {sum(a) / 8:.2f} s, patient {sum(p) / 8:.2f}, {100 * (sum(a) / sum(p) - 1):+.1f}% (shorter {sum(x < y - 1e-9 for x, y in zip(a, p))}, longer {sum(x > y + 1e-9 for x, y in zip(a, p))}); read {sum(t['read'] for t in T)}, wrong {sum(t['wrong'] for t in T)}, false claims {sum(t['false_claim'] for t in T)}; same airtime as referee's scaled {sum(abs(x - y) < 1e-9 for x, y in zip(a, g('scaled')))}/8", flush=True)
