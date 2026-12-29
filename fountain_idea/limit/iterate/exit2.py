"""The turbo code's transfer curve on the stream it sends: information per sent bit fed in -> information it returns about each sent bit
(its belief minus what that bit itself brought), at a given number of sent bits; set beside the search's curve (phase names, Gray).
usage: exit2.py SNR symbols [rounds]"""
import sys, numpy as np
sys.path.insert(0, "/Users/rob/rob/repos/ham_radio/fountain_idea/explore")
import model as m, gmsk, fit
snr, nsym = float(sys.argv[1]), int(sys.argv[2]); rounds = int(sys.argv[3]) if len(sys.argv) > 3 else 3; K = 1048; N = 3 * nsym; code = gmsk.Code(K, N); slot = code.order[:N]
T = fit.curve(snr, "gray", False); IA = fit.IA; print(f"SNR {snr}, {nsym} data symbols = {N} sent bits, {K / N:.4f} message bit per sent bit ({K / nsym:.3f} per symbol); search one pass gives {T[0]:.4f}, with all else known {T[-1]:.4f}")
print(f"search (phase names, Gray): in {np.round(IA, 2).tolist()}\n                          out {np.round(T, 3).tolist()}")
for I in np.r_[np.arange(.07, .2, .01), .22, .25]:
    out = []
    for seed in range(6):
        rng = np.random.default_rng(seed); u = rng.integers(0, 2, K); c = code.send(u)[:N]; s = m.Jinv(I); x = (1 - 2 * c) * s * s / 2 + s * rng.normal(size=N); full, _ = code.soft(np.bincount(slot, x, 5 * K), np.zeros(K), rounds); e = np.clip(full[slot], -30, 30) - x; out.append(m.info(e, c))
    back = float(np.interp(np.mean(out), np.r_[IA, 1.], np.r_[T, T[-1]])); print(f"  code fed {I:.3f} -> returns {np.mean(out):.3f} (spread {np.std(out):.3f}) -> search then gives {back:.4f}  {'UP' if back > I else 'down'}", flush=True)
