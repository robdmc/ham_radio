"""Fit an irregular repetition outer code to the step-named signal's transfer curve by linear programming:
maximise message bits per sent bit, subject to the decoding tunnel staying open by a margin. Saves curves in curves.npz."""
import sys, os, numpy as np, model as m
from scipy.optimize import linprog
IA = np.r_[np.linspace(0, .9, 19), .925, .95, .97, .985, .995]
def curve(snr, lab, diff, n=30000):
    f = f"{os.path.dirname(os.path.abspath(__file__))}/curve_{lab}_{int(diff)}_{snr}.npy"
    if not os.path.exists(f): np.save(f, np.mean([m.transfer(snr, lab, diff, IA, n, s) for s in (11, 12)], 0))
    return np.load(f)
def fit(T, degs, margin=.0, grid=np.linspace(.0, .995, 200)):
    t = np.interp(grid, np.r_[IA, 1.], np.r_[T, 1.]); s = m.Jinv(t); A = -np.array([m.J(np.sqrt(d - 1) * s) if d > 1 else np.zeros_like(s) for d in degs]).T
    r = linprog(-1 / np.array(degs, float), A_ub=A, b_ub=-(grid + margin * (1 - grid)), A_eq=np.ones((1, len(degs))), b_eq=[1.], bounds=(0, 1)); return r
if __name__ == "__main__":
    degs = [1, 2, 3, 4, 5, 6, 8, 10, 12, 16, 20, 24, 32, 40, 50, 64, 80, 100]
    for snr in [float(s) for s in sys.argv[1].split(",")]:
        for lab in ("gray", "natural"):
            T = curve(snr, lab, True); area = np.trapezoid(np.r_[T, 1.], np.r_[IA, 1.])
            for margin in (0., .03):
                r = fit(T, degs, margin)
                if r.status: print(snr, lab, "no fit", r.message); continue
                lam = r.x; rate = lam @ (1 / np.array(degs)); print(f"SNR {snr} step-{lab}: area {area:.4f} (x3 = {3 * area:.3f}); margin {margin}: fitted rate {rate:.4f} per bit = {3 * rate:.3f} bit/symbol; edge shares " + ", ".join(f"{d}:{x:.3f}" for d, x in zip(degs, lam) if x > 1e-4), flush=True)
