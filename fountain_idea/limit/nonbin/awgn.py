"""The code over 2^p-valued symbols alone: one-bit symbols in white noise at a fixed level, how many sent bits until read, against the limit (the setting of limit/code/bpsk.py:
same k = 1048, same noise seeds 50000 + i unless seed0= is given, decoder run from scratch at each length, lengths from 0.97 of the limit in steps of 2%).
usage: awgn.py ES/N0_dB TRIALS [p=6] [dc=3] [coef=opt|random] [mult=greedy|random|plain] [iters=100] [seed0=50000] [code=1] [first=random|info]
Prints mean bits used, the share of the limit in mean airtime and at the 50% point, and how often all checks held on a wrong word."""
import sys, time, numpy as np, nb
esn0, trials = float(sys.argv[1]), int(sys.argv[2]); opt = dict(a.split("=") for a in sys.argv[3:]); p = int(opt.get("p", 6)); iters = int(opt.get("iters", 100)); seed0 = int(opt.get("seed0", 50000))
k = 1048; s2 = 1 / (2 * 10 ** (esn0 / 10)); g = np.polynomial.hermite_e.hermegauss(80)
cap = lambda s2: 1 - np.sum(g[1] * np.logaddexp(0, -(2 / s2 + 2 / np.sqrt(s2) * g[0])) / np.log(2)) / np.sqrt(2 * np.pi); C = cap(s2)
t0 = time.time(); code = nb.Code(k, p, int(opt.get("dc", 3)), opt.get("coef", "opt"), opt.get("mult", "greedy"), int(opt.get("code", 1)), opt.get("first", "random"))
print(f"Es/N0 {esn0} dB: limit {C:.4f} bit per use, {k / C:.0f} uses | {' '.join(sys.argv[3:])} | N {code.N} M {code.M} loop {2 * code.girth[0]} ({-code.girth[1]} checks on one) rows {getattr(code, 'rows', None)} | built in {time.time() - t0:.1f} s", flush=True)
got, wrong, work = [], 0, 0; t0 = time.time()
for i in range(trials):
    rng = np.random.default_rng(seed0 + i); u = rng.integers(0, 2, k); x = code.encode(u); assert code.check(x); n = k / C * .97; Tmax = int(k / C * 2.2 / p) + 1
    c = code.send_bits(x, Tmax); L = 2 / s2 * (1 - 2 * c + np.sqrt(s2) * rng.normal(size=len(c))); ll = nb.bit_ll(L, p)
    while True:
        T = int(n) // p; hard, it, ok = code.decode(code.gather(ll, T), iters); work += it or iters
        if ok and np.array_equal(code.message(hard), u): break
        wrong += ok; n *= 1.02
        if int(n) // p > Tmax: T = Tmax; break
    got.append(T * p)
got = np.array(got); print(f"  RESULT Es/N0 {esn0} {' '.join(sys.argv[3:])}: {trials} trials, mean uses {got.mean():.0f} +- {got.std() / trials ** .5:.0f}, rate {k / got.mean():.3f}, share of the limit {k / C / got.mean():.3f} (mean airtime) "
      f"{k / C / np.median(got):.3f} (50% point), worst {got.max() * C / k:.2f} x limit, wrong words passing all checks {wrong}, {work / trials:.0f} rounds and {(time.time() - t0) / trials:.2f} s a trial", flush=True)
