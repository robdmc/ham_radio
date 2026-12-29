"""Reference: capacity of a channel whose input is limited in PEAK power, one complex sample at a time (Shamai & Bar-David 1995; Smith 1971).
Input |x| <= 1, noise complex Gaussian. The best input is a few rings with uniform phase; found here by Blahut-Arimoto over ring radii.
At 500 complex samples a second this bounds any signal strictly inside 500 Hz whose envelope never exceeds the peak, because its Nyquist
samples obey the same limit. Also: one ring only (constant power, any phase), and Shannon with mean power = peak. Writes peakcap.json."""
import json
import numpy as np
from scipy.special import i0e
from engine import SNRS, shannon


def cap(snr_peak, radii):
    """bits per complex sample, and the ring weights."""
    n0 = 1 / snr_peak; rho = np.linspace(1e-6, 1 + 9 * np.sqrt(n0), 6000); d = rho[1] - rho[0]; r = np.asarray(radii)[:, None]
    g = np.exp(-(rho - r) ** 2 / n0) * i0e(2 * rho * r / n0) / (np.pi * n0); f = 2 * np.pi * rho * g * d; p = np.full(len(radii), 1 / len(radii))
    for _ in range(3000):
        c = -(f * np.log(p @ g)).sum(1) - np.log(np.pi * np.e * n0); q = p * np.exp(c - c.max()); q /= q.sum()
        if abs(q - p).max() < 1e-9: p = q; break
        p = q
    c = -(f * np.log(p @ g)).sum(1) - np.log(np.pi * np.e * n0); return (p @ c) / np.log(2), p


if __name__ == "__main__":
    out = []; print(f"{'SNR 3k':>7}{'Shannon':>9}{'peak-limited':>13}{'% of Sh':>8}{'one ring':>9}{'% of Sh':>8}   rings used (radius: weight)")
    for s in SNRS:
        sp = 6 * 10 ** (s / 10); c, p = cap(sp, np.linspace(0, 1, 81)); c1, _ = cap(sp, [1.]); sh = float(shannon(s)); rings = ", ".join(f"{r:.2f}: {w:.2f}" for r, w in zip(np.linspace(0, 1, 81), p) if w > .01)
        out.append(dict(snr=s, shannon=sh, peak=500 * c, ring=500 * c1)); print(f"{s:7}{sh:9.0f}{500 * c:13.0f}{100 * 500 * c / sh:8.1f}{500 * c1:9.0f}{100 * 500 * c1 / sh:8.1f}   {rings}")
    json.dump(out, open("peakcap.json", "w"))
