"""Does choosing which way round the phase goes (adding whole turns to a symbol's glide) narrow the signal?
Same phase points at the symbol instants in every variant; only the path between them differs."""
import sys, time
import numpy as np
from scipy.signal import firwin, welch

FS, SPS, M = 8000, 30, 8
t = (np.arange(2 * SPS) + .5) / SPS - 1
g = np.where(abs(t) < 1, np.cos(np.pi * t / 2), 0); Q = np.cumsum(g / g.sum()); G = np.diff(np.r_[0, Q])


def wave(a):
    x = np.zeros((len(a) + 1) * SPS); x[:len(a) * SPS:SPS] = a
    return np.exp(1j * np.pi / M * np.cumsum(np.convolve(x, G)[:len(x)]))


def measures(a):
    s = wave(a); fr, P = welch(s, FS, "hann", 1024, return_onesided=False, detrend=False); o = np.argsort(abs(fr)); f, p = abs(fr[o]), P[o]
    c = np.cumsum(p); outside = np.maximum.accumulate(p[::-1])[::-1]; ok = np.flatnonzero(np.r_[outside[1:], 0] <= c / np.arange(1, len(p) + 1) * 10 ** -2.6)[0]
    w99 = 2 * f[np.searchsorted(c, .99 * c[-1])]; wtot = 2 * f[np.searchsorted(c, (1 - 10 ** -2.6) * c[-1])]
    out = lambda hz: 10 * np.log10(p[f > hz].sum() / p.sum())
    eff = p.sum() ** 2 / (p ** 2).sum() * FS / 1024
    hz = np.diff(np.unwrap(np.angle(s))) * FS / 2 / np.pi
    return dict(wrapped=np.mean(abs(a) > 7) * 100, rms=np.sqrt(np.mean(hz ** 2)), peak=abs(hz).max(), w99=w99, w26=2 * f[ok], w26tot=wtot, out500=out(250), out434=out(217), eff=eff)


def greedy(base, lam, far=2):
    """Each symbol: the whole-turn choice that least changes the tone, held near centre with weight lam."""
    a = base.copy(); prev = 0
    for k, b in enumerate(base):
        c = b + 16 * np.arange(-far, far + 1); a[k] = prev = c[np.argmin((c - prev) ** 2 + lam * c ** 2)]
    return a


def descend(a, cut, taps=481, sweeps=12, far=1, seed=1):
    """Flip one symbol's whole-turn choice at a time, keeping any flip that lowers the power outside +-cut Hz. Stops when no flip helps."""
    h = firwin(taps, cut, fs=FS, pass_zero=False); a = a.copy(); base = (a + 7) % 16 - 7; s = wave(a); y = np.convolve(s, h); rng = np.random.default_rng(seed)
    rot = {d: np.exp(2j * np.pi * d * Q) - 1 for d in (1, -1)}; n = 2 * SPS
    for sweep in range(sweeps):
        changed = 0
        for k in rng.permutation(len(a)):
            i = k * SPS; cur = y[i:i + n + taps - 1]; best = np.vdot(cur, cur).real; pick = None
            for d in (1, -1):
                if abs(a[k] + 16 * d - base[k]) > 16 * far: continue
                ds = s[i:i + n] * rot[d]; new = cur + np.convolve(ds, h); e = np.vdot(new, new).real
                if e < best * (1 - 1e-9): best, pick = e, (d, ds, new)
            if pick: d, ds, new = pick; a[k] += 16 * d; s[i:i + n] += ds; y[i:i + n + taps - 1] = new; changed += 1
        print(f"    sweep {sweep}: {changed} flips", file=sys.stderr)
        if not changed: break
    return a


def show(name, a):
    m = measures(a); print(f"{name:44}{m['wrapped']:7.1f}{m['rms']:7.1f}{m['peak']:7.0f}{m['w99']:7.0f}{m['w26']:7.0f}{m['w26tot']:8.0f}{m['out500']:8.1f}{m['out434']:8.1f}{m['eff']:7.0f}", flush=True)


if __name__ == "__main__":
    N = int(sys.argv[1]) if len(sys.argv) > 1 else 20000
    v = np.random.default_rng(0).integers(0, M, N); base = 2 * ((v - np.r_[0, v[:-1]]) % M) - (M - 1)
    print(f"{'rule':44}{'wrap %':>7}{'rms Hz':>7}{'peak':>7}{'99%':>7}{'26dB':>7}{'26dBtot':>8}{'>250':>8}{'>217':>8}{'eff':>7}")
    show("today: shortest way every symbol", base)
    for lam in (6.5, 5, 3, 2, 1, .5, .2): show(f"least turn, pull to centre {lam}", greedy(base, lam))
    for cut in (250, 217, 180):
        t0 = time.time(); a = descend(base, cut); show(f"search from today, least power beyond {cut}", a); print(f"    {time.time() - t0:.0f} s", file=sys.stderr)
    a = descend(greedy(base, 5), 250); show("search from least-turn 5, beyond 250", a)
    a = descend(base, 250, far=2); show("search from today, beyond 250, two turns", a)
    np.save(sys.argv[2], a) if len(sys.argv) > 2 else None
