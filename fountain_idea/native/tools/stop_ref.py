# /// script
# requires-python = ">=3.11"
# dependencies = ["numpy", "scipy", "numba"]
# ///
"""Test stretches for the stop-signal listener, with what explore/stop.py makes of them. uv run native/tools/stop_ref.py OUT, then cargo build --release -p rx --example stopcheck; ./target/release/examples/stopcheck OUT"""
import json, os, sys, time
from pathlib import Path
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "explore"))
import numpy as np, cpm, stop, talk
from scipy.stats import gamma
FS = 8000; CALL, OTHER = "XX0TEST", "XX0FAKE"
out = Path(sys.argv[1]); out.mkdir(exist_ok=True); rng = np.random.default_rng(1); cases = []
SNRS = (-15, -12, -9, -6)


def bits(v): return int(np.float64(v).view(np.uint64))      # exact: serde_json may miss the last bit of a decimal


def noise(n): return (rng.normal(size=n) + 1j * rng.normal(size=n)) * np.sqrt(FS / 3000 / 2)      # power 1 in 3 kHz


def shift(w, f): return w * np.exp(2j * np.pi * f * np.arange(len(w)) / FS)


def add(y, w, at, snr, f):
    a = int(at * FS); w = w[:len(y) - a]; y[a:a + len(w)] += 10 ** (snr / 20) * shift(w, f)


def fade(w, late, hz):
    """Two paths, each wandering at about this rate."""
    t = np.arange(len(w)) / FS
    def g(): return sum((rng.normal() + 1j * rng.normal()) * np.exp(2j * np.pi * rng.normal() * hz * t) for _ in range(8)) / 4
    return (g() * w + g() * np.r_[np.zeros(late), w[:-late]]) / np.sqrt(2)


def case(what, y, body, k, at, slot, secs=stop.SECS, slots=stop.SLOTS, off=4, first=.3, last=1.2, notch=True):
    y = y.astype(np.complex64); name = f"{len(cases):03d}.c64"; y.tofile(out / name); z = y.astype(complex); ear = stop.Ear(CALL, body, secs, slots, off)
    r = ear.hear(z, first, last, notch); t = time.perf_counter(); r = ear.hear(z, first, last, notch); t = time.perf_counter() - t
    v = stop.pattern(CALL, body, k, secs); w = cpm.wave("8hs2", v); g = shift(z[int(at * FS):], -slot); g0 = float(stop.going(g, w)); g1 = float(stop.going(z, w, .01))
    cases.append(dict(what=what, file=name, call=CALL, body=body.hex(), secs=secs, slots=list(slots), off=off, first=first, last=last, notch=notch, sent=[k, at, slot],
        odds=float(r[0]), hint=int(r[1]), start=float(r[2]), slot=int(r[3]), cpu=t, going=[g0, g1], cut=int(at * FS)))


N = int(2.45 * FS); some = lambda: (rng.bytes(16), int(rng.integers(8)), float(rng.uniform(.3, 1.2)))
for _ in range(20): b, k, at = some(); case("noise", noise(N), b, k, at, 0)
for snr in SNRS:
    for slot in stop.SLOTS:
        for _ in range(2): b, k, at = some(); y = noise(N); add(y, stop.reply(CALL, b, k), at, snr, slot + rng.uniform(-2, 2)); case(f"reply {snr}", y, b, k, at, slot)
for snr in (0, 5, 10, 15, 20):
    for _ in range(4): b, k, at = some(); y = noise(N); slot = int(rng.choice(stop.SLOTS)); add(y, stop.reply(OTHER, b, k), at, snr, slot + rng.uniform(-4, 4)); case(f"other {snr}", y, b, k, at, slot)
for snr in SNRS:
    for _ in range(4): b, k, at = some(); y = noise(N); slot = int(rng.choice(stop.SLOTS)); add(y, fade(stop.reply(CALL, b, k), int(rng.integers(4, 40)), .5), at, snr, slot + rng.uniform(-2, 2)); case(f"faded {snr}", y, b, k, at, slot)
for snr in SNRS:                                             # beside a steady tone and one keyed on and off, both strong
    for _ in range(4):
        b, k, at = some(); y = noise(N); slot = int(rng.choice(stop.SLOTS)); add(y, stop.reply(CALL, b, k), at, snr, slot + rng.uniform(-2, 2)); n = np.arange(N)
        add(y, np.ones(N, complex), 0, 20, slot + rng.uniform(-250, 250)); add(y, (np.sin(n * 2 * np.pi * 8 / FS) > 0) + 0j, 0, 15, slot + rng.uniform(-250, 250)); case(f"tones {snr}", y, b, k, at, slot)
for snr in (-12, -6, 0, 10, 20):
    b, k, at = some(); y = noise(N); add(y, stop.reply(CALL, b, k), at, snr, 1.3); case(f"strong {snr}", y, b, k, at, 0)
for snr in SNRS * 2: b, k, at = some(); y = noise(N); add(y, stop.reply(CALL, b, k), at, snr, -500 + rng.uniform(-2, 2)); case(f"no notch {snr}", y, b, k, at, -500, notch=False)
for secs, slots, off, first, last, T in ((2., (0, 250), 2, 0., 9., 3.3), (.5, stop.SLOTS, 4, .1, 1., 2.), (1., (0,), 6, 0., 4., 5.013), (5., (0, 500), 4, 0., 1., 6.2), (1., stop.SLOTS, 4, .7, 1.1, 1.803), (1., stop.SLOTS, 4, 0., .3, 2.45)):
    b, k, _ = some(); at = first + .1; y = noise(int(T * FS)); add(y, stop.reply(CALL, b, k, secs), at, -10, slots[-1] + 1.); case(f"shape {secs}", y, b, k, at, slots[-1], secs, slots, off, first, last)

# known signals, longer and shorter: there, there but late, another one there, nothing there
going = []
for T in (.2, .26, .5, 1.1, 2., 4.7, 12.):
    for what in ("there", "late", "other", "nothing"):
        for snr in (-15, -9, -3, 10):
            v, u = (rng.integers(0, 8, int(T * 800 / 3)) for _ in range(2)); w = cpm.wave("8hs2", v); y = noise(len(w) + int(rng.integers(0, 900)))
            if what != "nothing": add(y, cpm.wave("8hs2", u if what == "other" else v), {"late": .0035}.get(what, 0), snr, rng.uniform(-2, 2))
            y = y.astype(np.complex64); name = f"g{len(going):03d}.c64"; y.tofile(out / name); slack = float(rng.choice([.004, .01])); going.append(dict(what=f"{what} {T} {snr}", file=name, v=v.tolist(), slack=slack, odds=float(stop.going(y.astype(complex), w, slack))))

z = np.fromfile(out / cases[80]["file"], np.complex64); q = np.r_[z, z[:777]]; q = (q + 30 * shift(np.ones(len(q)), 77.7)).astype(np.complex64); q.tofile(out / "loud_in.c64"); cpm.loud(q.astype(complex), FS).astype(np.complex64).tofile(out / "loud_out.c64")
z = q[:len(q) // 15 * 15].astype(complex); thins = []
for i, (n, f) in enumerate(((len(z), 0), (len(z), 500), (len(z), -1000.3), (15 * 41, 100.), (15 * 40, 100.))): stop.thin(z[:n], f).astype(np.complex64).tofile(out / f"thin{i}.c64"); thins.append((n, f))
gam = [(float(x), float(a), float(gamma.sf(x, a))) for a in (.3, .5, 1, 2, 2.5, 3, 4, 5, 8, 13.7, 20, 47, 150) for x in np.r_[gamma.isf(10. ** -np.arange(0.01, 13, .25), a), gamma.isf([.999, 1e-30, 1e-100, 1e-250], a), .01, a, a + 1, a + .999]]
sizes = []
for s in (8, 16, 48, 128, 512, 1536):
    m = talk.model(s) if hasattr(talk, "model") else cpm.Cpm(s, max(16, s / 8)); l = stop.ladder(m); needs = np.r_[l, l * 1.0001, l * .9999, 0, 1e4].tolist(); sizes.append(dict(size=s, ladder=[bits(v) for v in l], needs=[bits(v) for v in needs], hints=[stop.hint(m, v) for v in needs]))
(out / "cases.json").write_text(json.dumps(dict(cases=cases, going=going, thins=thins, gamma=gam, sizes=sizes)))
print(len(cases), "stretches,", len(going), "for going; Python seconds per hear, 2.45 s:", np.median([c["cpu"] for c in cases if c["what"].startswith(("noise", "reply"))]))
