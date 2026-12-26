"""Two-tone dialling moved into the phase: exp(j b (sin w1 t + sin w2 t)), 4 low x 4 high tones = 16 symbols."""
import numpy as np, itertools
from scipy.special import jv
print("J0^2..J4^2 at 2.405", [round(float(jv(k, 2.405) ** 2), 3) for k in range(5)], "J0(1)", round(float(jv(0, 1)), 3))
N = 4096; t = np.arange(N) / N
def study(lo, hi, b):
    s = np.array([np.exp(1j * b * (np.sin(2*np.pi*a*t) + np.sin(2*np.pi*c*t))) for a, c in itertools.product(lo, hi)])
    G = abs(s @ s.conj().T) / N; p = [(a, c) for a, c in itertools.product(lo, hi)]
    one = [G[i, j] for i in range(16) for j in range(i) if (p[i][0] == p[j][0]) != (p[i][1] == p[j][1])]
    two = [G[i, j] for i in range(16) for j in range(i) if p[i][0] != p[j][0] and p[i][1] != p[j][1]]
    P = np.mean(abs(np.fft.fft(s, axis=1) / N) ** 2, 0); P = np.fft.fftshift(P); k = np.arange(-N//2, N//2)
    w = next(h for h in range(N//2) if P[abs(k) <= h].sum() >= .99)
    return max(one), np.mean(one), max(two), np.mean(two), 2 * w + 1
print("tones (cycles per symbol) | b | share one tone: max, mean corr | share none: max, mean | cells for 99% power")
for lo, hi in (((1,2,3,4),(5,6,7,8)), ((7,8,9,10),(11,12,13,14)), ((13,14,15,17),(19,21,23,25))):
    for b in (.5, 1, 2.405): print(lo, hi, b, *[round(float(x), 2) for x in study(lo, hi, b)])
