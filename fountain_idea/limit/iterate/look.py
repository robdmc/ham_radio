"""What the first soft bits truly hold, part by part (8-phase opening, 2-phase rest), for variants of the looks before the first decode.
Signals as limit/bench.py makes them (same messages, paths, noise per seed). True information per sent bit, with the best single scaling per part
(so that only the quality of the soft bits counts, not how well they are scaled).
usage: look.py CHANNEL SNR AIRTIME TRIALS SEED0 variant ...     variants are names in VARIANTS below"""
import sys, time, numpy as np
sys.path.insert(0, "/Users/rob/rob/repos/ham_radio/fountain_idea/limit"); sys.path.insert(0, "/Users/rob/rob/repos/ham_radio/fountain_idea/explore")
import bench, path
from gmsk import crc24


def info(x, c): return max(1 - np.mean(np.log2(1 + np.exp(-np.clip((1 - 2 * c) * x * s, -50, 50)))) for s in (.15, .2, .25, .3, .4, .5, .6, .7, .85, 1., 1.25, 1.5, 2.))


def signal(m, channel, snr, seed):
    msg, pth, noise = (np.random.default_rng([seed, k]) for k in range(3)); body = msg.bytes(128); x = np.asarray(m.send(body)); x = x / np.sqrt(np.max(abs(x) ** 2)); d, H = bench.draw(channel, pth)
    y = np.r_[np.zeros(bench.LEAD), bench.through(x, d, H), np.zeros(bench.TAIL)]; y = y + noise.normal(size=(len(y), 2)) @ [1, 1j] * np.sqrt(bench.FS / 3000 / 10 ** (snr / 10) / 2); return body, y


def first(m, y, n, body):
    """-> information per sent bit in each part at the first decode, and the seconds the looks took."""
    end = int((.25 + m.when(n) / 8000 + .014) * 8000) - 120; t0 = time.time(); raw, P, prior, Q, state, _ = m.begin(m.front(y)[:end], n); dt = time.time() - t0
    u = np.unpackbits(np.frombuffer(body + crc24(body).to_bytes(3, "big"), np.uint8)).astype(np.int64); cb = m.code.send(u); parts = [(p, int((~m.known[s]).sum())) for p, s, _ in m.heard_parts(n)]; d = sum(p.b * k for p, k in parts)
    x = m.bits(Q, prior) * (1 - 2 * m.flip[:d]); out, at = [], 0
    for p, k in parts: out.append(info(x[at:at + p.b * k], cb[at:at + p.b * k])); at += p.b * k
    return out + [np.nan] * (2 - len(out)), dt


if __name__ == "__main__":
    channel, snr, air, trials, seed0 = sys.argv[1], float(sys.argv[2]), float(sys.argv[3]), int(sys.argv[4]), int(sys.argv[5])
    for name in sys.argv[6:]:
        m = path.VARIANTS[name](128); n = m.count(air); R, T = [], []
        for seed in range(seed0, seed0 + trials):
            body, y = signal(m, channel, snr, seed); m.truth = m.symbols(body); r, dt = first(m, y, n, body); R.append(r); T.append(dt)
        R = np.array(R); print(f"{channel} {snr:g} dB, {air} s, {trials} signals from seed {seed0}: {name:14} 8-phase part {np.nanmean(R[:, 0]):.4f}  2-phase part {np.nanmean(R[:, 1]):.4f} bit per sent bit; looks take {np.mean(T):.1f} s", flush=True)
