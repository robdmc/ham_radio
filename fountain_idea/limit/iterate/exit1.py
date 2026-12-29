"""Transfer curves of the search for several labellings, absolute-phase and step (tone) naming; area check against whole/3."""
import sys, numpy as np, model as m
snrs = [float(s) for s in sys.argv[1].split(",")]; n = int(sys.argv[2]) if len(sys.argv) > 2 else 20000
IA = np.linspace(0, 1, 11)
for snr in snrs:
    w = np.mean([m.whole(snr, n, s) for s in (1, 2)]); print(f"SNR {snr}: whole {w:.3f} bit/symbol, whole/3 = {w / 3:.4f}", flush=True)
    for diff in (False, True):
        for lab in ("gray", "natural", "anti", "ssp", "msp"):
            g = m.transfer(snr, lab, diff, IA, n, 3); e = m.transfer(snr, lab, diff, IA, n, 4, bec=True)
            print(f"  {'step ' if diff else 'phase'} {lab:8} gauss {np.round(g, 3).tolist()} area {np.trapezoid(g, IA):.4f} | erasure {np.round(e, 3).tolist()} area {np.trapezoid(e, IA):.4f}", flush=True)
