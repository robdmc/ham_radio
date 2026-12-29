"""Where a pass spends its time: one signal, the listen (search and path fit) against the decoder steps. usage: prof.py SNR SECONDS [size]"""
import sys, time
from pathlib import Path
import numpy as np
sys.path[:0] = [str(Path(__file__).resolve().parents[1]), str(Path(__file__).resolve().parents[2] / "explore")]
from nonbin import modem, nb as nbc
from final.stream import FS
snr, t = float(sys.argv[1]), float(sys.argv[2]); size = int(sys.argv[3]) if len(sys.argv) > 3 else 128; m = modem.nb(size); rng = np.random.default_rng(1); body = rng.bytes(size); w = m.send(body); n = 2000 + len(w) + 400
y = np.zeros(n, complex); y[2000:2000 + len(w)] = w; y += (rng.normal(size=n) + 1j * rng.normal(size=n)) * np.sqrt(8000 / 3000 / 10 ** (snr / 10) / 2); y = m.front(y); end = int((.25 + t + .014) * FS) - 120; ns = m.count(t)
for rep in range(2):
    t0 = time.time(); raw, P, prior, Q, state, heard = m.begin(y[:end], ns); tb = time.time() - t0
t0 = time.time()
for _ in range(3): Q, state = m.listen(raw, P, prior, state)
tl = (time.time() - t0) / 3; code = m.nb; T = int(np.searchsorted(m.units[0][2], ns)) // 2; ll = np.log(np.random.default_rng(2).random((T, 64))); tot = code.gather(ll, T); c2v = np.full((code.M * code.dc, 64), 1 / 64)
for rounds in (24, 8):
    code.decode(tot, 1, c2v.copy()); t0 = time.time()
    for _ in range(3): code.decode(tot, rounds, c2v.copy())
    print(f"decode {rounds} rounds: {(time.time() - t0) / 3 * 1000:.0f} ms")
t0 = time.time()
for _ in range(3): [nbc.check_ll(tot, code.cv, code.ch, code.mul, a) for a in modem.SCALES]
print(f"{size} bytes, {t} s of signal: begin (tune + 3 listens) {tb * 1000:.0f} ms, one listen {tl * 1000:.0f} ms, scale judge {(time.time() - t0) / 3 * 1000:.0f} ms, units {T}")
[nbc.check_ll(tot, code.cv, code.ch, code.mul, a) for a in modem.SCALES]; t0 = time.time()
for _ in range(5): [nbc.check_ll(tot, code.cv, code.ch, code.mul, a) for a in modem.SCALES]
print(f"scale judge, warm: {(time.time() - t0) / 5 * 1000:.1f} ms")
# a whole try, as the receiver runs it: time inside listen() against the rest
acc = [0., 0]; orig = m.listen
def timed(*a, **k): t0 = time.time(); r = orig(*a, **k); acc[0] += time.time() - t0; acc[1] += 1; return r
m.listen = timed; m.rule = "off"
for rep in range(2): acc[:] = [0., 0]; t0 = time.time(); r = m.loop(y[:end], ns); tt = time.time() - t0
print(f"a whole try ({'read' if r else 'not read'}, {len(m.trace)} passes): {tt:.2f} s, of which {acc[1]} listens {acc[0]:.2f} s, the rest {tt - acc[0]:.2f} s = {(tt - acc[0]) / len(m.trace) * 1000:.0f} ms a pass")
