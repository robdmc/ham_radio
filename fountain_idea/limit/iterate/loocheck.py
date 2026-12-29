"""Is the leave-one-out believed signal honest? One signal: after each look before the first decode, compare it with the true signal:
rho = sum(true x conj(believed)) / sum(|believed|^2) (1 if honest), mean |believed|^2, and the noise estimate against the true noise per sample."""
import sys, numpy as np
sys.path.insert(0, "/Users/rob/rob/repos/ham_radio/fountain_idea/explore")
import cpm, probe
snr, air = float(sys.argv[1]), float(sys.argv[2]); opts = dict(a.split("=") for a in sys.argv[3:])
m = probe.Loo(128, 40., kind="8hs2", padding=False, thrifty=False, pre=int(opts.get("pre", 4)), wscale=float(opts.get("wscale", 1.))); n = round(air * m.rate); rng = np.random.default_rng(100); body = rng.bytes(128)
truth = np.eye(8)[m.symbols(body)][:n]; strue = cpm.believed(truth, cpm.table(m.kind), m.L, m.spr); w = m.send(body); N = 2000 + len(w) + 400; y = np.zeros(N, complex); y[2000:2000 + len(w)] = w
var = 8000 / 3000 / 10 ** (snr / 10); y += (rng.normal(size=N) + 1j * rng.normal(size=N)) * np.sqrt(var / 2); y = m.front(y); end = int((.25 + air + .014) * cpm.FS) - 120
orig = m.listen
def spy(z, P, prior, now=None, heard=True):
    Q, st = orig(z, P, prior, now, heard); l = m.loo; k = ~np.repeat(m.known[:n], m.spr); H = m.prev[0]; zc = z[:len(l)]; res = zc - (m.heard[:len(l)] if False else 0)
    full = Q * prior; full /= full.sum(1, keepdims=True); f = cpm.believed(full, cpm.table(m.kind), m.L, m.spr)
    # true noise in the receiver's samples: z minus the true signal through the fitted path is not available; use the genie fit of z on the true signal
    S = np.array([cpm.moved(np.r_[strue, np.zeros(8)], v)[:len(z)] for v in cpm.TAPS]).T; Ht = cpm.fit_path(z, S, np.ones(len(z)), st[2], m.R); tn = np.mean(abs(z - np.sum(Ht * S, 1)) ** 2)
    print(f"  look: leave-one-out rho {np.real(np.sum(strue[k] * l[k].conj()) / np.sum(abs(l[k]) ** 2)):.3f}, |.|^2 {np.mean(abs(l[k]) ** 2):.3f}  | full belief rho {np.real(np.sum(strue[k] * f[k].conj()) / np.sum(abs(f[k]) ** 2)):.3f}, |.|^2 {np.mean(abs(f[k]) ** 2):.3f}"
          f"  | noise est {np.mean(st[0]):.4f} true {tn:.4f}  strength {np.mean(st[1]):.4f} true {np.mean(np.sum(abs(Ht) ** 2, 1)):.4f}", flush=True)
    return Q, st
m.listen = spy; m.begin(y[:end], n)
