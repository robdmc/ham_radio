# /// script
# requires-python = ">=3.11"
# dependencies = ["numpy", "scipy", "numba"]
# ///
"""Blindly find Codec2 data packets (DATAC0/1/3/4/13/14) in a wideband IQ recording.

  uv run explore/datac.py RECORDING.wav          search
  uv run explore/datac.py RECORDING.wav --inject 0,6 also add known
                      packets with HF fading at these SNRs (in 3 kHz, against the band's noise) and score them

Run setup.sh first, or set CODEC2_LIB to a stock Codec2 library.
A signal counts only if Codec2 decodes the packet and its checksum passes.
"""
import argparse, ctypes as C, os, re, sys, time, wave
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path
import numba as nb, numpy as np, scipy.fft as sf
from scipy.signal import resample_poly

V = C.c_void_p
BUILT = Path(__file__).parent / "vendor/codec2/b/src" / ("libcodec2.dylib" if sys.platform == "darwin" else "libcodec2.so")
L = C.CDLL(os.environ.get("CODEC2_LIB", str(BUILT)))
L.freedv_open.restype = V
for name, args in dict(close=[V], nin=[V], rawdatarx=[V, V, V], set_frames_per_burst=[V, C.c_int], get_bits_per_modem_frame=[V],
                       rawdatacomptx=[V, V, C.c_char_p], rawdatapreamblecomptx=[V, V], rawdatapostamblecomptx=[V, V],
                       get_n_tx_modem_samples=[V], get_n_tx_preamble_modem_samples=[V], get_n_tx_postamble_modem_samples=[V]).items():
    getattr(L, "freedv_" + name).argtypes = args
L.freedv_gen_crc16.restype = C.c_ushort
L.freedv_gen_crc16.argtypes = [C.c_char_p, C.c_int]

# mode number, half width searched (Hz)
MODES = {"DATAC0": (14, 300), "DATAC1": (10, 900), "DATAC3": (12, 300), "DATAC4": (18, 150), "DATAC13": (19, 150), "DATAC14": (20, 160)}
FALSE_ALARM = 1e-9     # chance per frequency-time point in plain noise
NF = 1 << 18
LOOSE = 0.6            # first pass keeps anything within this share of the threshold; the second look decides


class Mode:
    def __init__(self, name):
        self.name, (self.number, self.half) = name, MODES[name]
        self.tx = L.freedv_open(self.number)
        self.bytes = L.freedv_get_bits_per_modem_frame(self.tx) // 8
        self.pre, self.data, self.post = (getattr(L, f"freedv_get_n_tx_{k}modem_samples")(self.tx) for k in ("preamble_", "", "postamble_"))
        self.n = self.pre + self.data + self.post
        w = self.packet(bytes(self.bytes - 2))
        self.templates = [(w[:self.pre], 0), (w[-self.post:], self.pre + self.data)]

    def packet(self, payload):
        """Complex baseband at 8 kHz, unit average power."""
        c = L.freedv_gen_crc16(payload, len(payload))
        o = np.zeros(self.n + 4000, np.complex64); a = o.ctypes.data
        L.freedv_rawdatapreamblecomptx(self.tx, a)
        L.freedv_rawdatacomptx(self.tx, a + 8 * self.pre, payload + bytes([c >> 8, c & 255]))
        L.freedv_rawdatapostamblecomptx(self.tx, a + 8 * (self.pre + self.data))
        o = o[:self.n] * np.exp(-2j * np.pi * 1500 * np.arange(self.n) / 8000)
        return o / np.sqrt(np.mean(abs(o) ** 2))

    def decode(self, audio):
        rx = L.freedv_open(self.number); L.freedv_set_frames_per_burst(rx, 1)
        buf, p, got = C.create_string_buffer(8192), 0, None
        while p + (k := L.freedv_nin(rx)) <= len(audio):
            r = L.freedv_rawdatarx(rx, buf, audio.ctypes.data + 2 * p); p += k      # `audio` stays alive throughout
            body = buf.raw[:self.bytes - 2]
            if r >= self.bytes and L.freedv_gen_crc16(body, len(body)).to_bytes(2, "big") == buf.raw[self.bytes - 2:self.bytes]:
                got = body; break
        L.freedv_close(rx)
        return got


@nb.njit(nogil=True, fastmath=True, cache=True)
def fill(X, centres, T, A):
    """Matched-filter spectra, one row per centre. X is wrapped at both ends so no index needs a modulo."""
    h = len(T) // 2; M = A.shape[1]
    A[:] = 0
    for i in range(len(centres)):
        c = centres[i]
        for j in range(h + 1): A[i, j] = X[c + j] * T[h + j]
        for j in range(h): A[i, M - h + j] = X[c - h + j] * T[j]


@nb.njit(nogil=True, fastmath=True, cache=True)
def refine(X, centre, T, t, step):
    """Exact correlation on a fine grid around a coarse peak: (power, centre, time as a fraction of the block)."""
    h = len(T) // 2; top, bc, bt = 0.0, centre, t
    for dc in range(-4, 5, 2):
        for dt in range(-3, 4):
            tt = t + dt * step / 4; w = np.exp(2j * np.pi * tt); z = np.exp(-2j * np.pi * h * tt); acc = 0j
            for j in range(-h, h + 1):
                acc += X[centre + dc + j] * T[j + h] * z; z *= w
            r = acc.real ** 2 + acc.imag ** 2
            if r > top: top, bc, bt = r, centre + dc, tt
    return top, bc, bt


@nb.njit(nogil=True, fastmath=True, cache=True)
def energy(E, valid, W, out):
    """Sliding energy over one preamble length."""
    for i in range(E.shape[0]):
        c = 0.0
        for q in range(W): c += E[i, q].real ** 2 + E[i, q].imag ** 2
        for q in range(valid):
            out[i, q] = c
            c += E[i, q + W].real ** 2 + E[i, q + W].imag ** 2 - E[i, q].real ** 2 - E[i, q].imag ** 2


@nb.njit(nogil=True, fastmath=True, cache=True)
def best(R, energy, valid, scale, r_out, q_out):
    """Best normalised correlation per frequency within each 1/8 of the block."""
    step = valid // 8
    for i in range(R.shape[0]):
        for z in range(8):
            top, at = 0.0, 0
            for q in range(z * step, (z + 1) * step):
                r = (R[i, q].real ** 2 + R[i, q].imag ** 2) / (energy[i, q] + 1e-20)
                if r > top: top, at = r, q
            r_out[i, z] = top * scale; q_out[i, z] = at


@nb.njit(nogil=True, fastmath=True, cache=True)
def confirm(X, centres, T, r, q, E, thr, scale, M, out):
    """Second look at every local peak of the first pass. Fills rows of (score, centre, time fraction)."""
    n, rows = 0, r.shape[0]
    for i in range(rows):
        for z in range(8):
            v = r[i, z]
            if v <= LOOSE * thr: continue
            if (i > 0 and r[i - 1, z] > v) or (i < rows - 1 and r[i + 1, z] > v): continue
            power, c, frac = refine(X, centres[i], T, q[i, z] / M, 1 / M)
            score = power / M ** 2 / (E[i, q[i, z]] + 1e-20) * scale
            if score > thr:
                out[n, 0], out[n, 1], out[n, 2] = score, c, frac; n += 1
    return n


def detect(x, fs, modes, threads=8, grid_hz=6.6, overlap=0.16, floors={}):
    """[(score, mode name, Hz from centre, packet start in seconds)], best first, one per place and mode.
    overlap (s) must exceed the longest pattern; patterns over ~0.2 s also need a finer grid_hz. floors: {mode name: lowest score kept}."""
    B, hop_s = fs / NF, NF / fs - overlap
    hop, centres = int(hop_s * fs), np.arange(0, NF, round(grid_hz / (fs / NF)))
    PAD = int(max(m.half for m in modes) / B) + 8
    groups = {}        # (half width, length) -> patterns; identical patterns are searched once
    for m in modes:
        for p, offset in m.templates:
            patterns = groups.setdefault((m.half, len(p)), [])
            for q in patterns:
                if abs(np.vdot(p, q[0])) > .999 * np.linalg.norm(p) * np.linalg.norm(q[0]):
                    q[1].append((m.name, offset)); break
            else: patterns.append((p, [(m.name, offset)]))
    plans = []
    for (half, length), patterns in groups.items():
        h = int(half / B); M = sf.next_fast_len(int(2.1 * h)); rt = M * B; k = np.arange(-h, h + 1)
        W, valid = int(round(length / 8000 * rt)), int(hop_s * rt) // 8 * 8 + 8
        prepared = []
        for p, owners in patterns:
            P = sf.fft(resample_poly(np.pad(p, (0, 400)), round(fs / 8000), 1), NF)[k]
            e, y = np.zeros(M, complex), np.zeros(M); e[k % M] = P; y[k % M] = abs(P) ** 2
            prepared.append((np.conj(P).astype(np.complex64), float((abs(sf.ifft(e)[:W]) ** 2).sum() / abs(sf.ifft(y)[0]) ** 2), owners))
        thr = 1 - FALSE_ALARM ** (1 / (2 * half * length / 8000 - 1))
        thr = max(thr, min(floors.get(name, 0) for _, _, owners in prepared for name, _ in owners))
        plans.append((M, rt, W, valid, thr, np.ones(len(k), np.complex64), prepared))

    def work(job):
        X, b, plan, cc = job
        M, rt, W, valid, thr, ones, prepared = plan
        A, out = np.empty((len(cc), M), np.complex64), []
        cp = cc + PAD
        fill(X, cp, ones, A); E = np.empty((len(cc), valid), np.float32); energy(sf.ifft(A, axis=1), valid, W, E)
        r, q, peaks = np.empty((len(cc), 8), np.float32), np.empty((len(cc), 8), np.int64), np.empty((len(cc) * 8, 3))
        for T, scale, owners in prepared:
            fill(X, cp, T, A); best(sf.ifft(A, axis=1), E, valid, scale, r, q)
            n = confirm(X, cp, T, r, q, E, thr, scale, M, peaks)
            for score, c, frac in peaks[:n]:
                out.append((float(score), owners, float(((c - PAD + NF // 2) % NF - NF // 2) * B), b / fs + frac * NF / fs))
        return out

    found = []
    with ThreadPoolExecutor(threads) as pool:
        for b in range(0, len(x) - fs // 4, hop):
            blk = x[b:b + NF]; X = np.pad(sf.fft(np.pad(blk, (0, NF - len(blk))), workers=threads), PAD, mode="wrap")
            for out in pool.map(work, [(X, b, plan, centres[c:c + 64]) for plan in plans for c in range(0, len(centres), 64)]):
                found += out
    keep, grid = [], {}
    for score, owners, f, t in sorted(found, key=lambda v: -v[0]):
        for name, offset in owners:
            start = t - offset / 8000; a, c = int(f // 40), int(start // .05)
            near = [k for i in (-1, 0, 1) for j in (-1, 0, 1) for k in grid.get((name, a + i, c + j), [])]
            if not any(abs(f - k[2]) < 40 and abs(start - k[3]) < .05 for k in near):
                h = (score, name, f, start); keep.append(h); grid.setdefault((name, a, c), []).append(h)
    return keep


def cut(x, fs, f, t, m):
    """One candidate as the 16-bit, 8 kHz audio Codec2 expects, centred on 1500 Hz."""
    seconds = m.n / 8000 + 0.6; n = int(seconds * 8000) // 2 * 2; up = round(fs / 8000); i0 = int((t - 0.25) * fs)
    a = np.zeros(n * up, np.complex64); lo, hi = max(i0, 0), min(i0 + n * up, len(x))
    if hi - lo < fs // 4: return None
    a[lo - i0:hi - i0] = x[lo:hi]
    X = sf.fft(a); df = fs / len(a); h = int((m.half + 40) / df); k = np.arange(-h, h + 1)
    Y = np.zeros(n, np.complex64); Y[(k + round(1500 / df)) % n] = X[(k + round(f / df)) % len(a)]
    y = sf.ifft(Y).real; y = np.concatenate([y / (y.std() + 1e-9) * 3000, np.zeros(8000)])
    return y.clip(-32000, 32000).astype(np.int16)


def decode_all(x, fs, hits, modes):
    by_name = {m.name: m for m in modes}
    def one(h):
        m = by_name[h[1]]; audio = cut(x, fs, h[2], h[3], m)
        return None if audio is None else m.decode(audio)
    with ThreadPoolExecutor(8) as pool:
        return list(pool.map(one, hits))


def load(path):
    centre, stamp = re.search(r"_(\d+)_(\d{4}-.*Z)\.wav$", Path(path).name).groups()
    with wave.open(str(path)) as w:
        fs = w.getframerate(); x = np.frombuffer(w.readframes(w.getnframes()), "<i2").astype(np.float32)
    return x[::2] + 1j * x[1::2], fs, int(centre), datetime.fromisoformat(stamp.replace("Z", "+00:00")).timestamp()


def fade(x, rng, delay=0.002, spread=1.0):
    """Poor HF path (Codec2's "MPP"): two equal paths 2 ms apart, 1 Hz Doppler spread. 8 kHz input."""
    d = int(delay * 8000); n = len(x) + d; y = np.zeros(n, complex); M = 1 << int(np.ceil(np.log2(n * 4)))
    H = np.exp(-np.fft.fftfreq(M, 1 / 8000) ** 2 / (4 * (spread / 2) ** 2)); q = np.flatnonzero(H > 1e-6)
    for k in (0, d):
        S = np.zeros(M, complex); S[q] = (rng.normal(size=len(q)) + 1j * rng.normal(size=len(q))) * H[q]
        g = sf.ifft(S) * M / np.sqrt(2 * np.sum(H ** 2)); y[k:k + len(x)] += g[k:k + len(x)] * x / np.sqrt(2)
    return y


def inject(x, fs, modes, snrs, each, rng, fading=True, place="random"):
    """Add `each` packets per mode and SNR. SNR is in 3 kHz against the band's median noise level at that moment.
    place="clear" picks a channel among the quietest fifth over the 2 s before sending, as a listening sender would."""
    y, truth, up, taken = x.copy(), [], round(fs / 8000), []
    free = lambda f, i, n: all(abs(f - g) > 1000 or i > j + k or j > i + n for g, j, k in taken)
    for m in modes:
        for snr in snrs:
            for _ in range(each):
                payload = rng.bytes(m.bytes - 2); w = m.packet(payload)
                w = resample_poly(np.pad(fade(w, rng) if fading else w, (0, 80)), up, 1)
                for _ in range(200):       # keep added packets off each other
                    i = int(rng.uniform(2.1, len(x) / fs - len(w) / fs - .5) * fs); f = rng.uniform(-.45, .45) * fs
                    if place == "random" and free(f, i, len(w)): break
                    if place == "random": continue

                    n = int(fs // 100); P = np.mean(abs(sf.fft(x[i - 2 * fs:i].reshape(-1, n), axis=1)) ** 2, 0)     # 100 Hz bins
                    half = int(m.half * 1.2 // 100) + 1; c = np.arange(int(-.45 * fs / 100), int(.45 * fs / 100))
                    worst = np.max([P[(c + j) % n] for j in range(-half, half + 1)], 0)
                    f = float(rng.choice(c[np.argsort(worst)[:len(c) // 5]]) * 100 + rng.uniform(-50, 50))
                    if free(f, i, len(w)): break
                else:
                    raise RuntimeError("no room for more test packets; use a smaller --each")
                taken.append((f, i, len(w)))
                seg = x[i:i + len(w) // fs * fs].reshape(-1, fs // 100)
                noise = np.median(abs(sf.fft(seg, axis=1)) ** 2) / np.log(2) / seg.shape[1] ** 2 * 30        # 30 bins of 100 Hz
                y[i:i + len(w)] += (np.sqrt(noise * 10 ** (snr / 10)) * w * np.exp(2j * np.pi * (f * np.arange(len(w)) / fs % 1))).astype(np.complex64)
                truth.append((m.name, f, i / fs, payload, snr))
    return y, truth


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("wav"); p.add_argument("--inject", help="SNRs in dB, such as 0,3,6"); p.add_argument("--each", type=int, default=5)
    p.add_argument("--steady", action="store_true", help="no fading on added packets"); p.add_argument("--place", choices=["random", "clear"], default="random")
    p.add_argument("--seconds", type=float, help="use only the first part"); p.add_argument("--modes", default=",".join(MODES))
    a = p.parse_args()
    x, fs, centre, t0 = load(a.wav); modes = [Mode(n) for n in a.modes.split(",")]
    if a.seconds: x = x[:int(a.seconds * fs)]
    truth = []
    if a.inject is not None: x, truth = inject(x, fs, modes, [float(v) for v in a.inject.split(",")], a.each, np.random.default_rng(0), not a.steady, a.place)
    clock = time.time(); hits = detect(x, fs, modes); t1 = time.time(); got = decode_all(x, fs, hits, modes); t2 = time.time()
    print(f"{Path(a.wav).name[:22]} {len(x) / fs:.0f} s: {len(hits)} candidates {({n: sum(h[1] == n for h in hits) for n in a.modes.split(',')})}, "
          f"search {t1 - clock:.0f} s, decode {t2 - t1:.0f} s")
    if truth:
        ours = {q[3] for q in truth}
        for m in modes:
            for snr in sorted({q[4] for q in truth}):
                mine = [q for q in truth if q[0] == m.name and q[4] == snr]
                seen = [any(h[1] == m.name and abs(h[2] - q[1]) < 12 and abs(h[3] - q[2]) < .03 for h in hits) for q in mine]
                print(f"  {m.name:<8} {snr:>4.0f} dB  added {len(mine)}, detected {sum(seen)}, decoded {sum(q[3] in got for q in mine)}")
        got = [None if g in ours else g for g in got]
    real = {}
    for h, g in zip(hits, got):
        if g is not None: real.setdefault((h[1], g), h)
    print(f"  real on-air packets with a valid checksum: {len(real)}")
    for (name, g), h in sorted(real.items(), key=lambda v: v[1][3]):
        print(f"    {datetime.fromtimestamp(t0 + h[3], timezone.utc):%H:%M:%S}Z {(centre + h[2]) / 1e3:.2f} kHz {name} score {h[0]:.2f}  {g[:40]!r}")


if __name__ == "__main__":
    main()
