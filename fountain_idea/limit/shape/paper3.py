"""Round 5, on paper, third pass: the shapes as they would go into the receiver (whole samples a symbol), with the reading that matters for
a code that swaps whole symbols with the search: as a whole (the loop's limit) and one SYMBOL at a time in one pass (where the loop starts).
Usage: paper3.py"""
import sys
import numpy as np
sys.path[:0] = ["../calc", "../dense"]
import engine as E
import reduced
SN = (-12, -6, 0, 6)


def both(c, Kp, new, Rs, nsym):
    """(whole, one symbol at a time) bit/s through the search of Kp symbols."""
    M, P, Kh, h, n = c["M"], c["P"], c["Kh"], c["h"], E.N; Fm, miss = reduced.model(c, Kp, new); u = c["u"][:nsym]; s = c["s"][new * n:(nsym + new) * n] * c["scale"]
    rng = np.random.default_rng(1009); noise = (rng.normal(size=nsym * n) + 1j * rng.normal(size=nsym * n)) / np.sqrt(2); k = np.arange(nsym); turn = np.exp(1j * np.pi * h * (M - 1) * (k - Kp + 1))[:, None]
    Fc = np.ascontiguousarray(Fm.conj()); e = (abs(Fm) ** 2).sum(1); Mk1 = M ** (Kp - 1); st = np.arange(P * Mk1); rot = np.exp(-2j * np.pi * Kh * np.arange(P) / P); dig = np.array(np.unravel_index(st % Mk1, (M,) * (Kp - 1))).sum(0); vmap = (st // Mk1 + dig) % M
    v = np.cumsum(u) % M; use = np.arange(Kp + 3, nsym - Kp - 4); out = []
    for snr in SN:
        var = n * Rs / 3000 / 10 ** (snr / 10); vm = var + miss; nz = np.ascontiguousarray((noise * np.sqrt(var)).reshape(nsym, n) * turn); y = np.ascontiguousarray(s.reshape(nsym, n) * turn + nz)
        dk, tk, pu, pv = E._fb(y, nz, Fc, e / vm, 2 / vm, rot, M, Kp, u.astype(np.int64), vmap.astype(np.int64), True); out.append((E.steady(dk[Kp - 1:], tk[Kp - 1:])[0] / np.log(2) * Rs, E._read(pv, v, M, use, tk)[0] * Rs))
    return np.array(out), miss


today = E.cpm_candidate(8, 1, 8, "hs", 2, seed=21); r0, _ = both(today, 2, 0, 8000 / 30, 40000)
print(f"{'shape, read by 512 histories':52}{'as a whole':>26}{'one symbol at a time':>28}{'whole against today %':>26}{'symbol against today %':>26}")
print(f"{'today: half sine x2, 30 samples (266.7/s)':52}" + " ".join(f"{v:6.0f}" for v in r0[:, 0]) + " " + " ".join(f"{v:6.0f}" for v in r0[:, 1]), flush=True)
for bt, L, sps in ((.23, 4, 24), (.25, 4, 25), (.28, 4, 26), (.3, 4, 27), (.35, 4, 29), (.4, 4, 30)):
    c = E.cpm_candidate(8, 1, 8, "gauss", L, bt=bt, seed=21); Rs = 8000 / sps; r, miss = both(c, 2, (L - 2) // 2, Rs, 30000)
    print(f"{f'Gaussian {bt} x{L}, {sps} samples ({Rs:.1f}/s, {c['wd'] * Rs:.0f} / {c['wt'] * Rs:.0f} Hz), misses {10 * np.log10(miss):.0f} dB':52}" + " ".join(f"{v:6.0f}" for v in r[:, 0]) + " " + " ".join(f"{v:6.0f}" for v in r[:, 1]) + "   " + " ".join(f"{100 * (v / w - 1):+5.1f}" for v, w in zip(r[:, 0], r0[:, 0])) + "   " + " ".join(f"{100 * (v / w - 1):+5.1f}" for v, w in zip(r[:, 1], r0[:, 1])), flush=True)
