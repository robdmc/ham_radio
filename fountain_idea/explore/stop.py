# /// script
# requires-python = ">=3.11"
# dependencies = ["numpy", "scipy", "numba"]
# ///
"""The stop signal: one short reply that says "done, I have this message", and how long the next one should be sent before listening.

  uv run explore/stop.py RECORDING.wav [...]       how often does it go off on real bands with nobody replying? and is it heard there? A few minutes

The reply is a second of our own modem's symbols (cpm.py), all of them drawn from the receiving station's callsign, the message itself and one of eight
lengths. The sender knows whom it is sending to and what, so it knows all eight possible replies in advance, and listens for those only. Another contact's
reply is other symbols, even if it is for the same message.
Ear: quarter-second pieces, each fitted in step, added by strength. A fit counts only by how far it beats replies nobody would send, tried at the same
moment: signals are not plain noise, and without that others' replies pass.
"""
import hashlib, sys
from functools import lru_cache
import numpy as np, scipy.fft as sf
from scipy.ndimage import maximum_filter1d, uniform_filter1d
from scipy.stats import gamma
import cpm

FS = 8000; R = FS / 15; SECS = 1.; PIECE = .25; RATE = FS / 30
HINTS, DECOYS = 8, 8
SLOTS = (0, 500, -500, 1000, -1000)                          # Hz from the sender: where a reply may be, so the receiver can choose one it hears as clear
BAR = 1e-6                                                   # chance of a false stop per listen


def ladder(m): return m.first * 1.33 ** np.arange(HINTS)     # what the eight hints mean: seconds of signal before the first pause. The shortest is the least a message can take


def hint(m, need): return int(min(np.searchsorted(ladder(m), need), HINTS - 1))


def pattern(call, body, k, secs=SECS):
    """Phases of the reply by station `call` to this message with hint k. k >= HINTS: decoys, never sent."""
    seed = int.from_bytes(hashlib.sha256(bytes([k]) + call.strip().upper().encode() + b"\0" + body).digest()[:16], "big"); return np.random.default_rng(seed).integers(0, 8, round(secs * RATE))


def reply(call, body, k, secs=SECS): return cpm.wave("8hs2", pattern(call, body, k, secs))


def thin(y, f=0.):
    """8 kHz -> 533 samples/s around f. The length must be a multiple of 15."""
    n = len(y); k = n // 15; Y = sf.fft(y); q = np.arange(-(k // 2), k - k // 2); Z = np.zeros(k, complex); Z[q % k] = Y[(q + round(f * n / FS)) % n]; return sf.ifft(Z) / 15


class Ear:
    def __init__(self, call, body, secs=SECS, slots=SLOTS, off=4):
        """call, body: the station and message whose "done" is awaited; off: how far a reply may be mistuned, Hz (both radios' errors cancel, as the receiver replies where it hears the sender)"""
        self.q = q = round(PIECE * R); self.p = p = int(secs * R) // q; self.slots, self.F = slots, np.arange(-off, off + .1); T = []
        for k in range(HINTS + DECOYS):
            w = np.r_[reply(call, body, k, secs), np.zeros(600)]; s = thin(w[:len(w) // 15 * 15])[:p * q].reshape(p, q); s = s / np.sqrt(np.sum(abs(s) ** 2, 1))[:, None]; T.append(s * np.exp(2j * np.pi * self.F[:, None, None] * np.arange(q) / R))
        self.T = np.array(T); self.ready = {}

    def hear(self, y, first, last, notch=True):
        """Did a reply start between first and last (seconds into y)? (odds of so good a fit by chance, hint, start, slot): small odds = heard. y: 8 kHz, tuned to the sender."""
        p, q = self.p, self.q; best = (1., 0, 0., 0)
        for slot in self.slots:
            z = y[:len(y) // 15 * 15]
            if notch: z = z * np.exp(-2j * np.pi * slot * np.arange(len(z)) / FS); z = z - cpm.loud(z, FS); z = thin(z)
            else: z = thin(z, slot)
            a = max(0, round(first * R)); L = min(round(last * R) - a + 1, len(z) - a - p * q); z = z[a:a + L + p * q]; N = sf.next_fast_len(len(z))
            if N not in self.ready: self.ready[N] = sf.fft(self.T, N).conj()
            C = abs(sf.ifft(sf.fft(z, N) * self.ready[N])) ** 2; e = np.r_[0, np.cumsum(abs(z) ** 2)]; J = 0
            for i in range(p): J = J - (q - 1) * np.log(np.maximum(1 - C[:, :, i, i * q:i * q + L] / (e[(i + 1) * q:][:L] - e[i * q:][:L] + 1e-20), 1e-9))       # replies x tunings x starts; mean 1 per piece on noise
            lv = J.mean(1); g = (lv.sum(0) - lv.max(0)) / (len(lv) - 1) / p; g = maximum_filter1d(uniform_filter1d(g, 41, mode="nearest"), 121, mode="nearest"); J = J / np.maximum(1., 1.1 * g)
            own = J[:HINTS]; k, f, l = np.unravel_index(own.argmax(), own.shape); odds = min(1., gamma.sf(own[k, f, l], p) * own.size * len(self.slots))
            if odds < best[0]: best = (odds, int(k), (a + l) / R, slot)
        return best


@lru_cache
def strangers(n):
    """Other signals like ours, as references for what a wrong guess scores."""
    rng = np.random.default_rng(3); return [thin(cpm.wave("8hs2", rng.integers(0, 8, n // 30 + 2))[:n]) for _ in range(8)]


def going(y, w, slack=.004):
    """Is this known signal w in y, starting at y's start? Odds of so good a fit by chance, judged like Ear against wrong signals. slack: seconds of timing error."""
    n = min(len(w), len(y)) // 15 * 15; q = round(PIECE * R); p = n // 15 // q; F = np.arange(-3, 3.1); lags = range(-int(slack * R), int(slack * R) + 3)
    if not p: return 1.
    z = thin(y[:n]); V = np.array([np.roll(z, -l)[:p * q].reshape(p, q) for l in lags]); E = np.sum(abs(V) ** 2, 2); turn = np.exp(-2j * np.pi * np.arange(q) / R * F[:, None])

    def fits(s): s = s[:p * q].reshape(p, q); c = abs(np.einsum("lpq,pq,fq->lfp", V, s.conj(), turn, optimize=True)) ** 2; return (-(q - 1) * np.log(np.maximum(1 - c / (E[:, None] * np.sum(abs(s) ** 2, 1) + 1e-20), 1e-9))).sum(2)
    usual = max(1., 1.1 * np.mean([fits(s) for s in strangers(n)]) / p); return min(1., gamma.sf(fits(thin(w[:n])).max() / usual, p) * len(F) * len(lags))


def alarms(job):
    """Listen on a real band where nobody sends our replies; then again with one added. (odds on nothing, {SNR: heard})."""
    import datac, find, paths
    rec, count, seed = job; x, fs, *_ = datac.load(rec); rng = np.random.default_rng(seed); out = []; secs = len(x) / fs
    for _ in range(count):
        f, t = rng.uniform(-.4, .4) * fs, rng.uniform(3, secs - 6); y, _ = find.baseband(x, fs, f, t, 2.45); body = rng.bytes(16); ear = Ear("AA1AA", body); quiet = ear.hear(y, .3, 1.2); got = {}
        i = int(t * fs); s = x[i:i + fs].reshape(-1, fs // 100); noise = np.median(abs(sf.fft(s, axis=1)) ** 2) / np.log(2) / s.shape[1] ** 2 * 30
        k = int(rng.integers(HINTS)); w = paths.replay(np.r_[cpm.wave("8hs2", rng.integers(0, 8, 400)), reply("AA1AA", body, k), np.zeros(80)], rng); w = w[401 * 30:]; at = rng.uniform(.3, 1.2); a = int(at * FS); w = w[:len(y) - a]
        # clear slot, as the receiver would choose if both ends heard the same: quietest of the five over the second before
        z, _ = find.baseband(x, fs, f, t - 1.5, 1.); slot = min(SLOTS, key=lambda v: np.mean(abs(thin(z[:len(z) // 15 * 15], v)) ** 2))
        for snr in (-15, -12, -9, -6):
            v = y.copy(); v[a:a + len(w)] += np.sqrt(noise) * 10 ** (snr / 20) * w * np.exp(2j * np.pi * (slot + rng.uniform(-2, 2)) * np.arange(len(w)) / FS); r = ear.hear(v, .3, 1.2); got[snr] = (r[0] < BAR and r[1] == k, r[0] < BAR and r[1] != k)
        other = []                                           # somebody else's "done" for the very same message, at any moment that puts it in the way
        for snr in (0, 10, 20):
            w = paths.replay(np.r_[cpm.wave("8hs2", rng.integers(0, 8, 400)), reply("BB2BB", body, int(rng.integers(HINTS))), np.zeros(80)], rng)[401 * 30:]; a = int(rng.uniform(.1, 1.4) * FS); w = w[:len(y) - a]
            v = y.copy(); v[a:a + len(w)] += np.sqrt(noise) * 10 ** (snr / 20) * w * np.exp(2j * np.pi * (int(rng.choice(SLOTS)) + rng.uniform(-4, 4)) * np.arange(len(w)) / FS); other.append(ear.hear(v, .3, 1.2)[0])
        out.append((quiet[0], got, other))
    return out


def main():
    from concurrent.futures import ProcessPoolExecutor
    n = 60; recs = sys.argv[1:]
    with ProcessPoolExecutor(7) as pool: R_ = [v for r in pool.map(alarms, [(r, n, k) for k, r in enumerate(recs)]) for v in r]
    q = np.sort([v[0] for v in R_]); print(f"nobody replying, {len(q)} listens: smallest odds {q[:4]}; under 1e-1, 1e-2, 1e-3: {[float(np.mean(q < t)) for t in (.1, .01, .001)]}")
    q = np.sort([o for v in R_ for o in v[2]]); print(f"another station's reply to the same message, 0 to 20 dB, {len(q)} listens: smallest odds {q[:4]}; under 1e-1, 1e-2, 1e-3: {[float(np.mean(q < t)) for t in (.1, .01, .001)]}")
    print("reply heard, %, by SNR:", {s: round(100 * np.mean([v[1][s][0] for v in R_])) for s in R_[0][1]}, " right message, wrong hint:", sum(v[1][s][1] for v in R_ for s in v[1]))


if __name__ == "__main__": main()
