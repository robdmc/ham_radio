# /// script
# requires-python = ">=3.11"
# dependencies = ["numpy", "scipy", "numba"]
# ///
"""Sends one message through the real modem (explore/) and records what every stage held, for index.html beside this file.

  uv run explain/journey/record.py explore/recordings/NAME.wav [--snr -6] [--seeds 1-12]     which seeds make a clear example?
  uv run explain/journey/record.py "explore/recordings/k3fef_7060000_2026-12-25T19:57:10.554Z.wav" --snr -9 --seed 7 --write     the run in index.html (rewrites its DATA line)

Nothing is reimplemented: the code's own functions run, with hooks that keep what passes through them.
"""
import argparse, json, re, sys
from pathlib import Path
import numpy as np, scipy.fft as sf
HERE = Path(__file__).resolve().parent; EX = HERE.parents[1] / "explore"; sys.path[:0] = [str(EX), str(EX / "squeeze")]
import contextlib, cpm, find, gmsk, pred, stop, talk
from pad import SIZES, mask
FS = 8000
FOLLOW = 57      # the symbol the page follows: the reader has it wrong at first, the decoder puts it right, and that alone puts both its neighbors right
TEXT = "Water is low at north camp. Please send two filters and a box of AA batteries by Friday."


def run(rec, snr, seed, text=TEXT):
    with contextlib.chdir(EX / "squeeze"): P = pred.load(qso="qso.txt")
    raw = P.copy().send(text); cost = P.copy()._run(pred.lock(pred.tidy(text)), pred.RATE, 1, np.zeros(1000, np.uint8))[1]
    size = next(s for s in SIZES if s >= len(raw)); block = mask(raw + bytes(size - len(raw))); m = talk.model(size); v = m.symbols(block); w = m.send(block)
    rng = np.random.default_rng(seed); longest = 8.; w = w[:int(longest * FS)]; t0 = talk.LEAD + rng.uniform(0, 1); off = rng.uniform(-1500, 1500)
    y = talk.band(rec, rng, t0 + len(w) / FS + .5, off); faded = talk.Road(rng, "measured", len(w) / FS + .1)(w); i = round(t0 * FS); clean = np.zeros(len(y), complex); clean[i:i + len(w)] = 10 ** (snr / 20) * faded[:len(w)] * np.exp(2j * np.pi * off * np.arange(len(w)) / FS); y = y + clean
    log = dict(hits=None, looks=[], tries=[])
    big = talk.model(SIZES[-1]); keep = {}
    real = find.find, talk.fits, cpm.Cpm.attempt, cpm.Cpm.begin, cpm.Cpm.listen, gmsk.Code.soft, cpm.Cpm.tune, cpm.search
    real_find, real_fits, real_attempt, real_begin, real_listen, real_soft, real_tune, real_search = real
    def h_search(yy, H, ww, *rest): keep.setdefault("seen", []).append((yy.copy(), H.copy(), ww.copy(), rest)); return real_search(yy, H, ww, *rest)

    def h_find(*a): r = real_find(*a); log["hits"] = r[0]; return r
    def h_fits(mm, l): r = real_fits(mm, l); log["looks"][-1]["fits"][mm.bytes] = (float(r[0]), float(r[1] / (8 * mm.bytes + 24))); return r
    def h_begin(s, yy, n): keep["seen"] = []; log["looks"].append(dict(n=n, fits={})); r = real_begin(s, yy, n); keep["y"] = yy; return r
    def h_tune(s, yy, n): r = real_tune(s, yy, n); keep["tuning"] = (float(r[0]), int(r[1])); return r
    def h_listen(s, z, P_, prior, now=None, heard=True):
        r = real_listen(s, z, P_, prior, now, heard); keep["Q"], keep["heard"] = r[0].copy(), s.heard.copy(); keep["priors"] = keep.get("priors", []) + [prior.copy()]; keep["looksQ"] = keep.get("looksQ", []) + [r[0].copy()]; return r
    def h_soft(s, L, state, rounds): r = real_soft(s, L, state, rounds); keep.setdefault("soft", []).append((s.k, r[0][:s.k].copy(), L[:s.k].copy(), r[0].copy())); return r
    def h_attempt(s, yy, n, loops=10, begun=None):
        keep["soft"] = []; keep["priors"] = []; keep["looksQ"] = [begun[3].copy()]; keep["seen"] = keep["seen"][:3]; keep["first_heard"] = begun[5].copy(); r = real_attempt(s, yy, n, loops, begun)
        log["tries"].append(dict(n=n, size=s.bytes, ok=bool(r), soft=[x for x in keep["soft"]], box=list(keep["priors"]), Q=keep["looksQ"], heard=[keep["first_heard"], keep["heard"]], raw=begun[0].copy(), tuning=keep["tuning"], seen=list(keep["seen"][2:]), first=keep["seen"][0])); return r
    def put(fs): find.find, talk.fits, cpm.Cpm.attempt, cpm.Cpm.begin, cpm.Cpm.listen, gmsk.Code.soft, cpm.Cpm.tune, cpm.search = fs
    put((h_find, h_fits, h_attempt, h_begin, h_listen, h_soft, h_tune, h_search))
    try: got = talk.hear(y, longest)
    finally: put(real)
    back = P.copy().take(got[0]) if got else None
    return dict(text=text, raw=raw, cost=cost, size=size, block=block, m=m, v=v, w=w, t0=t0, off=off, y=y, clean=clean, log=log, got=got, back=back, big=big, snr=snr)


def leans(m, p):
    """Phase odds that came from three separate bits, back to the three: log odds of a 0, for the bits as they went on the air."""
    p = p + 1e-15; return np.array([np.log(p[:, m.bit[:, j] == 0].sum(1) / p[:, m.bit[:, j] == 1].sum(1)) for j in range(m.b)]).T


def firmed(m, good, k):
    """The first listen once more, same signal and same path, with the decoder's odds put in for symbol k alone."""
    yy, H, ww, (X, prior, *rest) = good["seen"][0]; same = cpm.search(yy, H.copy(), ww, X, prior, *rest); assert np.allclose(same, good["Q"][0], atol=1e-6)
    prior = prior.copy(); prior[k] = good["box"][0][k]; return cpm.search(yy, H.copy(), ww, X, prior, *rest)


def fine(p):
    """Odds as two characters each: -300 ln p, in base 75. Fine enough to multiply."""
    c = np.minimum(5624, np.round(-300 * np.log(np.maximum(p, 1e-9)))).astype(int).ravel(); return "".join(chr(48 + x // 75) + chr(48 + x % 75) for x in c)


ints = lambda a, scale=1: np.round(np.asarray(a, float) * scale).astype(int).ravel().tolist()
pair = lambda z, scale: ints(np.stack([np.real(z), np.imag(z)], -1), scale)


def pack(r, rec):
    """What the page needs of a run, as plain numbers. The signal is scaled so that what arrives of ours has power 1."""
    m, L = r["m"], r["log"]; good = L["tries"][-1]; assert good["ok"] and r["back"] == r["text"]; n = good["n"]; hit = L["hits"][0]; N = 3 * n
    # what truly arrived of our signal, noise left out, put through the same steps as the receiver's own input
    i = round((hit[0] - .25) * FS); z = r["clean"][i:] * np.exp(-2j * np.pi * hit[1] * np.arange(len(r["clean"]) - i) / FS); clean = m.cut(m.front(z), n, good["tuning"])[:N]; unit = 1 / np.sqrt(np.mean(abs(clean) ** 2))
    # the finder's map, for the window that caught it: find.find's own steps
    big = r["big"]; y = find.quieten(r["y"].astype(np.complex64), FS); _, T, which = find.patterns(big); start = big.starts * 2; w = hit[3]; T = T[:which[start < find.WINDOWS[-1] * find.RATE].max() + 1]; upto = np.array([np.sum(start + find.WIDE <= w * find.RATE)]); need = find.gamma.isf(find.ODDS, upto)[0]
    secs = 6; X = sf.fft(y[:secs * FS]); M = round(secs * find.RATE); q = np.arange(-(M // 2), M - M // 2); rows = []; F = np.arange(-.48 * FS, .48 * FS, find.STEP)
    for f in F: Z = np.zeros(M, np.complex64); Z[q % M] = X[(q + round(f * secs)) % len(X)]; rows.append(find.score(sf.ifft(Z), T, which, start, upto)[0] / need)
    A = np.array(rows); A = A[:len(A) // 4 * 4, :M // 16 * 16].reshape(len(A) // 4, 4, -1, 16).max((1, 3))
    # share of our signal's power in each Hz, over 40,000 random symbols
    W = cpm.wave(m.kind, np.random.default_rng(1).integers(0, 8, 40000)); W = W[:len(W) // 800 * 800].reshape(-1, 800); h = np.hanning(800); S = np.mean(abs(sf.fft(W * h, axis=1)) ** 2, 0) / np.sum(h ** 2) / FS
    seen = good["seen"]; own = [t for t in L["tries"] if t["size"] == r["size"]]
    return dict(text=r["text"], cost=ints(r["cost"], 100), squeezed=r["raw"].hex(), mask=mask(bytes(r["size"])).hex(), block=r["block"].hex(), crc=f"{gmsk.crc24(r['block']):06x}", k=m.code.k, perm=ints(m.code.perm), order=ints(m.code.order[:1400]),
        v="".join(map(str, r["v"][:534])), known="".join(str(int(x)) for x in m.known[:534]), flip=["".join(map(str, f)) for f in m.flip[:470]], n=n, snr=r["snr"], band=int(re.search(r"_(\d+)_", Path(rec).name)[1]), t0=round(r["t0"], 4), off=round(r["off"], 1), hit=[round(float(x), 4) for x in hit],
        map=["".join(chr(48 + min(74, int(x * 25))) for x in row) for row in A], mapF=[float(F[0]), find.STEP * 4], mapT=16 / find.RATE,
        air=pair(good["raw"][:N] * unit, 100), clean=pair(clean * unit, 100), H=[pair(s[1][:N] * unit, 100) for s in seen],      # the path as fitted at every listen; the first of them already leans on the reader's own guesses (cpm.begin refits twice)
        first=pair(good["first"][1][:N] * unit, 100),      # the path from the known symbols alone
        Q=[fine(Q[:n]) for Q in good["Q"]],
        box=[ints(leans(m, p[:n]), 100) for p in good["box"]], end=ints(ending(m, good, n), 100), chunk=fine(own[0]["Q"][0]), follow=FOLLOW, firm=fine(firmed(m, good, FOLLOW)[FOLLOW - 6:FOLLOW + 7]),      # what the decoder handed back before listens 2 and 3, for each bit on the air; what it believed at the end; one symbol made firm; chunk: the first read of the first try
         soft=[ints(np.clip(s[1], -20, 20), 10) for s in good["soft"]], wrong=[errs(r, s[1]) for s in good["soft"]],
        tries=[dict(t=round(t["n"] / m.rate, 2), wrong=errs(r, t["soft"][-1][1]), ok=t["ok"]) for t in own], looks=[dict(t=round(q["n"] / m.rate, 2), fits={s: [round(a, 1), round(b, 2)] for s, (a, b) in q["fits"].items()}) for q in L["looks"]],
        psd=[round(float(10 * np.log10(S[j % 800])), 1) for j in range(-150, 151)], psdStep=10)


def ending(m, good, n):
    """What the decoder believed of every bit on the air when the check passed; known symbols 0."""
    known = m.known[:n]; d = int((~known).sum()); out = np.zeros((n, m.b)); out[~known] = np.clip(good["soft"][-1][3][m.code.order[:d * m.b].reshape(d, m.b)], -30, 30) * (1 - 2 * m.flip[:d]); return out


def errs(r, soft):
    u = np.unpackbits(np.frombuffer(r["block"] + gmsk.crc24(r["block"]).to_bytes(3, "big"), np.uint8)); return int(np.sum((soft < 0) != u))


def brief(r):
    L = r["log"]; print(f"  {len(r['raw'])} bytes in {r['size']}; hits {[(round(h[0] - r['t0'], 4), round(h[1] - r['off'], 1), round(h[2], 1), h[3]) for h in L['hits'][:2]]}; got {r['got'] and round(r['got'][1], 3)} {r['back'] == r['text']}")
    print("   looks", [(round(k["n"] / 266.667, 2), {s: (round(a, 1), round(b, 2)) for s, (a, b) in sorted(k["fits"].items(), key=lambda q: -q[1][0])[:2]}) for k in L["looks"]])
    for t in L["tries"]: print("   try", t["size"], round(t["n"] / 266.667, 2), t["ok"], "wrong bits after each decode", [errs(r, s[1]) if t["size"] == r["size"] else "-" for s in t["soft"]])


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); p.add_argument("rec"); p.add_argument("--snr", type=float, default=-6); p.add_argument("--seeds", default="1-10"); p.add_argument("--seed", type=int); p.add_argument("--dump", type=Path, help="the data alone, to a file"); p.add_argument("--write", action="store_true"); a = p.parse_args()
    if a.seed is None:
        lo, hi = map(int, a.seeds.split("-"))
        for s in range(lo, hi + 1): print("seed", s); brief(run(a.rec, a.snr, s))
    else:
        r = run(a.rec, a.snr, a.seed); brief(r)
        if a.write or a.dump:
            d = json.dumps(pack(r, a.rec), separators=(",", ":"))
            if a.dump: a.dump.write_text(d)
        if a.write:
            page = HERE / "index.html"; t = page.read_text(); assert t.count("\nconst DATA = ") == 1
            page.write_text(re.sub(r"\nconst DATA = .*", lambda _: "\nconst DATA = " + d + ";", t)); print(len(d), "characters of data written")
