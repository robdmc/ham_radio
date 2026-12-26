# /// script
# requires-python = ">=3.11"
# dependencies = ["numpy", "scipy", "numba"]
# ///
"""Find our own signals (cpm.py) anywhere in a recording, told nothing about where or when, then decode them.

  uv run explore/find.py RECORDING.wav [...] [--seconds 120] [--each 6] [--snrs=-6,0] [--modem tones8-128] [--path measured] [--out FILE]

Search: every frequency (16.7 Hz steps) and every start time (1.9 ms steps). At each, how well do the short known runs fit, each judged against
the power around it (so a loud burst cannot win by being loud), added over the first .5, 1, 2, 4 and 8 s? On plain noise a fit scores as an
exponential variable of mean 1, so the sum's odds are known.
Each place that passes gets a second look, now adding the runs in step for half a second at a time, which places it to about 1 Hz and 5 ms.
Test: frames added as compare.py does it, several per recording at once; the decoder with the place given is the yardstick.
"""
import argparse, json, sys, time
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
from pathlib import Path
import numba as nb, numpy as np, scipy.fft as sf
from scipy.ndimage import median_filter
from scipy.stats import gamma
import compare, cpm, datac, modems, paths

RATE = 8000 / 15                                             # search samples per second: two per symbol
STEP = 100 / 6                                               # Hz between searched frequencies
WIDE = 12                                                    # search samples in one known run
USUAL = round(1.5 * RATE)
WINDOWS = (.5, 1, 2, 4, 8)                                   # seconds of signal looked at
ODDS = 1e-6                                                  # chance of a false first find, per place and window, on plain noise: loose, since the second look is cheap
SURE = 1.5                                                   # how far over its own threshold a second look must be; other signals reach about 1.6, ours at -12 dB in 3 kHz rarely less than 2


@lru_cache
def patterns(m):
    """The known runs as they arrive: (distinct patterns at 8 kHz, the same at WIDE search samples, which pattern each run has)."""
    rng = np.random.default_rng(0); seen, T, which = {}, [], []
    for i in m.starts:
        key = tuple(m.v[i:i + m.run])
        if key not in seen:
            a = 0
            for _ in range(600):                             # unknown neighbours average out
                v = rng.integers(0, m.M, m.run + 12); v[6:6 + m.run] = key; w = cpm.wave(m.kind, v)
                a = a + w * np.exp(1j * np.pi * (m.M - 1) / m.M * np.arange(len(w)) / m.sps)
            a = a * np.exp(-1j * np.pi * (m.M - 1) / m.M * np.arange(len(a)) / m.sps); A = sf.fft(a); A[abs(sf.fftfreq(len(a), 1 / 8000)) > RATE / 2] = 0
            seen[key] = len(T); T.append(sf.ifft(A)[6 * m.sps:][:WIDE * 15])
        which.append(seen[key])
    T = np.array(T); S = T[:, ::15]; return T, (S / np.sqrt(np.sum(abs(S) ** 2, 1))[:, None]).astype(np.complex64), np.array(which)


@nb.njit(cache=True, fastmath=True, nogil=True)
def score(z, T, which, start, upto):
    """Sum of run scores for a frame starting at each sample: samples x windows. upto: how many runs each window holds."""
    n, W = len(z), T.shape[1]; L = np.zeros((len(T), n), np.float32); e = 0.; p = z.real ** 2 + z.imag ** 2
    for k in range(len(T)):
        for m in range(n - W):
            e = 0.; c = 0j
            for j in range(W): e += p[m + j]
            for j in range(W): c += z[m + j] * T[k, j].conjugate()
            L[k, m] = -(W - 1) * np.log(max(1 - (c.real ** 2 + c.imag ** 2) / (e + 1e-20), 1e-3))
        s = 0.                                               # what is usual here within USUAL samples either side: a steady signal may resemble a run all the time
        for m in range(min(USUAL, n)): s += L[k, m]
        c0 = min(USUAL, n); old = np.zeros(USUAL + 1, np.float32)
        for m in range(n):
            if m + USUAL < n: s += L[k, m + USUAL]; c0 += 1
            if m > USUAL: s -= old[(m - USUAL - 1) % (USUAL + 1)]; c0 -= 1
            old[m % (USUAL + 1)] = L[k, m]; L[k, m] /= max(1., s / c0)
    out = np.zeros((len(upto), n), np.float32); S = np.zeros(n, np.float32); r = 0
    for w in range(len(upto)):
        while r < upto[w]:
            l = L[which[r]]; d = start[r]
            for m in range(n - d): S[m] += l[m + d]
            r += 1
        out[w] = S
    return out


def quieten(x, fs, over=8.):
    """Take out narrow spots far above their surroundings, over the whole band: cpm.loud's rule."""
    n = fs // 2; hop = n // 2; win = np.sqrt(np.hanning(n + 1)[:n]).astype(np.float32); pad = np.r_[np.zeros(hop, np.complex64), x, np.zeros(n + hop, np.complex64)]; out = np.zeros_like(pad)
    for i in range(0, len(pad) - n + 1, hop):
        F = sf.fft(pad[i:i + n] * win); p = abs(F) ** 2; near = median_filter(p, 61, mode="wrap") / np.log(2) + 1e-20; hot = p > over * near; F[hot] *= over * near[hot] / p[hot]; out[i:i + n] += sf.ifft(F) * win
    return out[hop:hop + len(x)]


def find(x, fs, m):
    """[(start s, frequency Hz, how far over the threshold, seconds of signal needed)], best first. One entry per place."""
    x = quieten(x, fs); _, T, which = patterns(m); start = m.starts * 2; T = T[:which[start < WINDOWS[-1] * RATE].max() + 1]; wins = [w for w in WINDOWS if w <= m.seconds] ; upto = np.array([np.sum(start + WIDE <= w * RATE) for w in wins]); need = gamma.isf(ODDS, upto)
    secs = len(x) // fs // 3 * 3; X = sf.fft(x[:secs * fs]); N = round(secs * RATE); q = np.arange(-(N // 2), N - N // 2); hits = []
    for f in np.arange(-.48 * fs, .48 * fs, STEP):
        Z = np.zeros(N, np.complex64); Z[q % N] = X[(q + round(f * secs)) % len(X)]; S = score(sf.ifft(Z), T, which, start, upto) / need[:, None]
        for w in range(len(wins)):
            i = np.flatnonzero(S[w] > 1)
            while len(i):                                    # best of each cluster
                near = i[i < i[0] + 40]; b = near[S[w, near].argmax()]; hits.append((b / RATE, f, float(S[w, b]), wins[w])); i = i[i >= i[0] + 40]
    first = apart(hits); second = [h for h in (confirm(x, fs, m, *h[:2]) for h in first) if h]; return apart(second), len(first)


def apart(hits):
    """Best first, leaving out weaker finds beside a better one: a real signal also shows weakly at nearby places."""
    kept = []
    for h in sorted(hits, key=lambda h: -h[2]):
        if not any(abs(k[1] - h[1]) < 250 and (abs(k[0] - h[0]) < .1 or abs(k[0] - h[0]) < 8 and h[2] < .6 * k[2]) for k in kept): kept.append(h)
    return kept


def baseband(x, fs, f, t, secs):
    """8 kHz audio-rate signal centred on f, with t at modems.LEAD."""
    i = round((t - modems.LEAD) * fs); n = round((secs + .55) * 100) * fs // 100; y = np.zeros(n, np.complex64); a, b = max(0, i), min(len(x), i + n); y[a - i:b - i] = x[a:b]
    k = n * 8000 // fs; X = sf.fft(y); q = np.arange(-k // 2, k // 2); Y = np.zeros(k, complex); g = round(f * n / fs); Y[q % k] = X[(q + g) % n]; return sf.ifft(Y) * 8000 / fs, g * fs / n


def confirm(x, fs, m, t, f):
    """Second look at a place, now using that the phase holds between known runs for half a second at a time: exact place, or None.
    (start s, frequency Hz, how far over the threshold, seconds of signal needed). Looks +-45 Hz and +-8 ms around."""
    long = min(m.seconds, WINDOWS[-1]); y, f = baseband(x, fs, f, t, long); Y = sf.fft(y); Y[abs(sf.fftfreq(len(y), 1 / 8000)) > RATE / 2 + 45] = 0; y = sf.ifft(Y); T, _, which = patterns(m); T = T / np.sqrt(np.sum(abs(T) ** 2, 1))[:, None]
    r = np.flatnonzero(m.starts + m.run < long * m.rate); lags = np.arange(-64, 65, 8); F = np.arange(-45, 45.1, 1); tm = m.starts[r] / m.rate; n = T.shape[1]; P = np.r_[0, np.cumsum(abs(y) ** 2)]
    at = 2000 + m.starts[r] * m.sps + lags[:, None]; V = y[at[..., None] + np.arange(n)]; E = (P[at + n] - P[at]) / (WIDE * (1 + 90 / RATE))                   # lags x runs x samples; power expected of a chance fit
    ramp = np.exp(-2j * np.pi * F[:, None] * np.arange(n) / 8000); C = np.einsum("lrs,fs,rs->lfr", V, ramp, T[which[r]].conj(), optimize=True) / np.sqrt(E)[:, None] * np.exp(-2j * np.pi * (F[:, None] - (m.M - 1) / 2 / m.M * m.rate) * tm)
    J = np.zeros(C.shape[:2]); best = None
    for k in range(round(2 * long)):
        b = (tm >= k / 2) & (tm < k / 2 + .5); J += abs(C[:, :, b].sum(2)) ** 2 / max(1, b.sum()); over = J.max() / gamma.isf(1e-10, k + 1)
        if (over > SURE if best is None else over > best[2]): i, g = np.unravel_index(J.argmax(), J.shape); best = [t + lags[i] / 8000, f + F[g], over, best[3] if best else (k + 1) / 2]
    return best


def add(x, fs, m, rng, snrs, each, path):
    """Add frames to x, well apart in time or frequency. Returns [(body, SNR, start of the signal, frequency)]."""
    put = []; secs = len(x) / fs
    while len(put) < each * len(snrs):
        t, f = rng.uniform(1, secs - m.seconds - 1.5), rng.uniform(-.44, .44) * fs
        if any(abs(f - g) < 700 and abs(t - u) < m.seconds + 1 for _, _, u, g in put): continue
        snr = snrs[len(put) % len(snrs)]; body = rng.bytes(m.bytes); w = m.send(body); w = w / np.sqrt(np.mean(abs(w) ** 2)); got = {}
        def keep(y): got["y"] = y
        compare.trial(x, fs, w, f, t, snr, int(rng.integers(1 << 31)), keep, path); a = int(t * fs) - int(.5 * fs); got["i"] = a; put.append((body, snr, t, f)); x[a:a + len(got["y"])] = got["y"]
    return put


def one(job):
    rec, name, snrs, each, path, seconds, seed, own, only = job; m = compare.ours(own)[name]; x, fs, *_ = datac.load(rec); x = x[:int(seconds * fs)].copy(); rng = np.random.default_rng(seed)
    put = add(x, fs, m, rng, snrs, each, path); t0 = time.process_time(); H, first = find(x, fs, m); cost = time.process_time() - t0; out, used = [], set()
    for body, snr, t, f in put:
        told = (0., m.seconds, False) if only else compare.our_receive(m, body, fs, f + rng.uniform(-5, 5), rng.uniform(-.005, .005), x[int(t * fs) - int(.5 * fs):int((t + m.seconds + .55) * fs)])
        k = next((k for k, h in enumerate(H) if -.006 < h[0] - t < .012 and abs(h[1] - f) < 6), None); row = dict(rec=Path(rec).name, snr=snr, t=t, f=f, told=told[0], told_s=told[1], found=k is not None)
        if k is not None:
            used.add(k); h = H[k]; row.update(over=h[2], window=h[3], df=h[1] - f, dt=h[0] - t)
        if k is not None and not only:
            y, g = baseband(x, fs, h[1], h[0], m.seconds); r = m.receive(y); ok = r is not None and r[0] == body
            row.update(blind=float(ok), blind_s=max(r[1], h[3]) if ok else m.seconds, wrong=r is not None and not ok)
        out.append(row)
    return out, [(Path(rec).name, *h) for k, h in enumerate(H) if k not in used], cost, len(x) / fs, first


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); p.add_argument("recordings", nargs="+"); p.add_argument("--seconds", type=float, default=120); p.add_argument("--each", type=int, default=3)
    p.add_argument("--snrs", default="-6,0"); p.add_argument("--modem", default="tones8-128"); p.add_argument("--path", default="measured"); p.add_argument("--out"); p.add_argument("--jobs", type=int, default=6); p.add_argument("--own", default=compare.OWN)
    p.add_argument("--only", action="store_true", help="find, but do not decode"); a = p.parse_args(); snrs = [float(v) for v in a.snrs.split(",")]
    with ProcessPoolExecutor(a.jobs) as pool: R = list(pool.map(one, [(r, a.modem, snrs, a.each, a.path, a.seconds, k, a.own, a.only) for k, r in enumerate(a.recordings)]))
    rows = [v for r in R for v in r[0]]; extra = [v for r in R for v in r[1]]; bits = 8 * compare.ours(a.own)[a.modem].bytes
    if a.out: json.dump([rows, extra], open(a.out, "w"), default=float)
    print(f"{a.modem}, {a.path} paths, {len(R)} recordings\n{'SNR':>5} {'frames':>7} {'found':>6} {'decoded blind':>14} {'decoded, told':>14} {'bit/s blind':>12} {'told':>5}")
    for s in snrs:
        v = [r for r in rows if r["snr"] == s]; b = sum(r.get("blind", 0) for r in v); t = sum(r["told"] for r in v); bs = sum(r.get("blind_s", compare.ours(a.own)[a.modem].seconds) for r in v); ts = sum(r["told_s"] for r in v)
        print(f"{s:5g} {len(v):7} {sum(r['found'] for r in v):6} {b:14.0f} {t:14.0f} {b * bits / bs:12.0f} {t * bits / ts:5.0f}")
    print(f"other finds: {len(extra)} (first look: {sum(r[4] for r in R)}) in {sum(r[3] for r in R) / 60:.0f} min of band; wrong answers {sum(r.get('wrong', 0) for r in rows)}; seconds of signal before it is noticed: {np.mean([r['window'] for r in rows if r['found']]):.1f} on average; search cost {sum(r[2] for r in R) / sum(r[3] for r in R):.2f} s of one core per second of band")


if __name__ == "__main__":
    main()
