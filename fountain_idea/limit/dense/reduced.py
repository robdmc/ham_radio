"""What a dense shape carries when it is read by a SMALLER search than the exact one (limit/calc/engine.py does the sums).
The exact search of a filtered shape covers K = pulse length + filter length symbols. A reduced search covers K' of them: the symbols
it leaves out (the oldest, the newest, or both) are averaged over in its waveform table, and what that leaves unexplained is counted as
more noise. The result is what a receiver built on that table can get (a lower bound on the signal's rate, exact when K' = K):
  whole: any code, the search and the decoder working as one;  bits: a binary code in one pass (Gray on the phase reached or the tone).
Usage: reduced.py [symbols]"""
import sys, json, time
import numpy as np
from scipy.signal import firwin
sys.path.insert(0, "../calc")
import engine as E
SN = (-6, -3, 0, 3, 6, 9)


def model(c, Kp, new):
    """Table of the K'-symbol search: the exact table averaged over `new` newest and K - K' - new oldest symbols; and the power it misses."""
    M, K, h = c["M"], c["K"], c["h"]; old = K - Kp - new; F = (E.table(M, h, c["q"], K, c["fir"]) * c["scale"]).reshape((M,) * K + (E.N,)); a = 2 * np.arange(M) - (M - 1)
    for i in range(old): F = F * np.exp(-1j * np.pi * h * a).reshape((1,) * i + (M,) + (1,) * (K - i))      # an older symbol left out counts as a finished turn of the phase state
    Fm = F.mean(axis=tuple(range(old)) + tuple(range(K - new, K)), keepdims=True); miss = float(np.mean(abs(F - Fm) ** 2)); return Fm.reshape(M ** Kp, E.N), miss


def rates(c, Kp, new, Rs, nsym, seed=3, snrs=SN, post=True, weight=1.):
    M, P, Kh, h, n = c["M"], c["P"], c["Kh"], c["h"], E.N; Fm, miss = model(c, Kp, new); u = c["u"][:nsym]; s = c["s"][new * n:(nsym + new) * n] * c["scale"]
    rng = np.random.default_rng(1000 + seed); noise = (rng.normal(size=nsym * n) + 1j * rng.normal(size=nsym * n)) / np.sqrt(2); k = np.arange(nsym); turn = np.exp(1j * np.pi * h * (M - 1) * (k - Kp + 1))[:, None]
    Fc = np.ascontiguousarray(Fm.conj()); e = (abs(Fm) ** 2).sum(1); Mk1 = M ** (Kp - 1); P2 = P * M // np.gcd(P, M); st = np.arange(P2 * Mk1); rot = np.exp(-2j * np.pi * Kh * np.arange(P2) / P)
    dig = np.array(np.unravel_index(st % Mk1, (M,) * (Kp - 1))).sum(0) if Kp > 1 else 0; vmap = (st // Mk1 + dig) % M; v = np.cumsum(u) % M; use = np.arange(Kp + 3, nsym - Kp - 4); out = []
    for snr in snrs:
        var = n * Rs / 3000 / 10 ** (snr / 10); vm = var + weight * miss; nz = np.ascontiguousarray((noise * np.sqrt(var)).reshape(nsym, n) * turn); y = np.ascontiguousarray(s.reshape(nsym, n) * turn + nz)
        dk, tk, pu, pv = E._fb(y, nz, Fc, e / vm, 2 / vm, rot, M, Kp, u.astype(np.int64), vmap.astype(np.int64), post); whole = E.steady(dk[Kp - 1:], tk[Kp - 1:])[0] / np.log(2)
        bits = max(E._read(pu, u, M, use, tk)[1], E._read(pv, v, M, use, tk)[1]) if post else np.nan; out.append((snr, whole * Rs, bits * Rs))
    return np.array(out), miss


if __name__ == "__main__":
    nsym = int(sys.argv[1]) if len(sys.argv) > 1 else 6000; out = open("reduced.jsonl", "a")
    today = E.cpm_candidate(8, 1, 8, "hs", 2, seed=5); r0, _ = rates(today, 2, 0, 8000 / 30, 20000); print("today (8 phases, 266.67/s, 512 histories)      whole " + " ".join(f"{v:5.0f}" for v in r0[:, 1]) + "\n" + " " * 49 + "bits  " + " ".join(f"{v:5.0f}" for v in r0[:, 2]), flush=True)
    shapes = (("8 phases half sine x2 + 2-symbol filter", (8, 1, 8, "hs", 2), 2, .45, ((4, 0), (3, 0), (3, 1), (2, 1), (2, 0), (2, 2))),
              ("8 phases rectangular x1 + 2-symbol filter", (8, 1, 8, "rec", 1), 2, .45, ((3, 0), (2, 0), (2, 1))),
              ("4 phases half sine x2 + 2-symbol filter", (4, 1, 4, "hs", 2), 2, .45, ((4, 0), (3, 0), (3, 1), (2, 1))),
              ("16 phases half sine x2 + 2-symbol filter", (16, 1, 16, "hs", 2), 2, .45, ((2, 1), (2, 0))))
    for name, (M, Kh, P, kind, L), e, fc, plans in shapes:
        c = E.cpm_candidate(M, Kh, P, kind, L, fir=firwin(e * E.N + 1, fc, fs=E.N), extra=e, seed=5); Rs = 500 / max(c["wd"], c["wt"])
        print(f"{name}: {Rs:.1f} symbols/s, peak over mean {c['papr']:.2f} dB, widths {c['wd'] * Rs:.0f} / {c['wt'] * Rs:.0f} Hz", flush=True)
        for Kp, new in plans:
            t = time.time(); hist = P * M ** Kp
            if hist > 40000: continue
            r, miss = rates(c, Kp, new, Rs, nsym if hist <= 5000 else 2500)
            tag = f"  search {hist:6} histories, leaves out {c['K'] - Kp - new} old {new} new (misses {10 * np.log10(max(miss, 1e-12)):6.1f} dB)"
            print(f"{tag:49}whole " + " ".join(f"{v:5.0f}" for v in r[:, 1]) + "   gain % " + " ".join(f"{100 * (v / w - 1):+4.0f}" for v, w in zip(r[:, 1], r0[:, 1])) + "\n" + " " * 49 + "bits  " + " ".join(f"{v:5.0f}" for v in r[:, 2])
                  + "   gain % " + " ".join(f"{100 * (v / w - 1):+4.0f}" for v, w in zip(r[:, 2], r0[:, 2])) + f"   ({time.time() - t:.0f} s)", flush=True)
            out.write(json.dumps(dict(name=name, Rs=Rs, papr=c["papr"], K=c["K"], Kp=Kp, new=new, hist=hist, miss=miss, rates=r.tolist())) + "\n"); out.flush()
