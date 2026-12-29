"""What not knowing the path must cost, as a bound: with constant-power symbols, information(symbols; signal) >= information with the path known - information(path; signal | symbols),
and the last term is sum over paths of the integral over fading frequency f of log2(1 + rho * S(f)), rho = that path's signal energy per second over the noise density, S its fading
spectrum (area 1). So this is the MOST the unknown path can cost (in truth less: the signal alone already says something about the path).
Two-path channels of limit/bench.py: two equal paths, Gaussian fading spectrum, spread = 2 sigma. usage: noncoh.py"""
import numpy as np
f = np.linspace(-6, 6, 240001); df = f[1] - f[0]
print("channel      dB   most the unknown path can cost, bit/s   signal with the path known (budget 22:50, long run)   share   | what the modem pays: known symbols 12.7% + its gap to the true path")
known = {("moderate", -12): 166, ("moderate", -6): 348, ("moderate", 0): 558, ("disturbed", -12): 167, ("disturbed", -6): 353, ("disturbed", 0): 570, ("quiet", -12): None, ("quiet", -6): None, ("quiet", 0): None}
gap = {("moderate", -12): .136, ("moderate", -6): .084, ("moderate", 0): .044, ("disturbed", -12): .218, ("disturbed", -6): .159, ("disturbed", 0): .060}
for name, spread in (("quiet", .1), ("moderate", .5), ("disturbed", 1.)):
    s = spread / 2; S = np.exp(-f * f / (2 * s * s)) / (s * np.sqrt(2 * np.pi))
    for snr in (-12, -6, 0):
        rho = 10 ** (snr / 10) * 3000 / 2; cost = 2 * np.sum(np.log2(1 + rho * S)) * df; k = known[(name, snr)]; g = gap.get((name, snr))
        print(f"{name:10} {snr:4}   {cost:6.1f}" + (f"   {k:5}   {100 * cost / k:5.1f}%" if k else "") + (f"   | {100 * (1 - .873 / (1 + g)):.1f}%" if g is not None else ""))
