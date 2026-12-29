"""How honest the soft bits of each part are, after the receiver's one common scale: truth against claim, pass by pass, on tries that fail.
calib.py channel snr share trials: listens for `share` of the airtime t35 needed (from out/final.jsonl)."""
import json, sys; sys.path[:0] = ["limit", "explore"]
import numpy as np, bench
from gmsk import known_bits
from splice import modems, cpms
ch, snr, share, n = sys.argv[1], float(sys.argv[2]), float(sys.argv[3]), int(sys.argv[4]); need = {}
for l in open("limit/splice/out/final.jsonl"):
    r = json.loads(l)
    if r["modem"] == "t35" and r["channel"] == ch and r["snr"] == snr: need[r["seed"]] = r["airtime"]
m = modems.built("t35"); log = []
real = m.code.soft
def soft(L, ext, rounds): log.append(1); return real(L, ext, rounds)
grab = []; kb = cpms.known_bits
T = {}
for seed in list(need)[:n]:
    msg, path, noise = (np.random.default_rng([seed, k]) for k in range(3)); body = msg.bytes(128); x = m.send(body); d, H = bench.draw(ch, path); y = np.r_[np.zeros(2000), bench.through(x, d, H), np.zeros(bench.TAIL)]; y = y + noise.normal(size=(len(y), 2)) @ [1, 1j] * np.sqrt(8000 / 3000 / 10 ** (snr / 10) / 2)
    y = m.front(y); t = need[seed] * share; k = m.count(t); y = y[:int((.25 + t + .014) * 8000) - 120]; sent = m.symbols(body); u = np.unpackbits(np.frombuffer(body + cpms.crc24(body).to_bytes(3, "big"), np.uint8)).astype(int); c = 1 - 2 * m.code.send(u)
    xs = []; orig = m.bits
    slotted = []
    def soft(L, ext, rounds, real=real): slotted.append(L); return real(L, ext, rounds)
    m.code.soft = soft; bc = np.bincount
    def spy(s, w=None, minlength=0): xs.append(w); return bc(s, w, minlength)
    np.bincount = spy
    try: m.attempt(y, k)
    finally: np.bincount = bc; m.code.soft = real
    a = m.parts[0].b * int((~m.known[:m.parts[0].n]).sum()); X = xs[2::3]             # two calls in honesty, then the one decoded
    for i, x in enumerate(X):
        for part, s in (("8", slice(0, a)), ("2", slice(a, len(x)))): h = np.tanh(x[s] / 2); T.setdefault((i, part), []).append((np.sum(h * c[s.start:len(x)][:len(h)]), np.sum(h * h), known_bits(x[s]), len(h)))
for i in range(0, 10, 1):
    if (i, "8") in T: print("pass", i, "signals", len(T[i, "8"]), *(f"| part {p}: truth/claim {np.sum(np.array(T[i, p])[:, 0]) / np.sum(np.array(T[i, p])[:, 1]):.2f}, claims {np.sum(np.array(T[i, p])[:, 2]) / np.sum(np.array(T[i, p])[:, 3]):.3f} bit/bit" for p in "82"))
