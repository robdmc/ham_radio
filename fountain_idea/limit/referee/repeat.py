"""Same samples, same modem: is the answer the same each time? repeat.py DIR ORDER...: reads those signals in that order in this fresh process; prints airtime and a print of the last soft state."""
import sys, os
if os.environ.get("ONE"): os.environ.update(OMP_NUM_THREADS="1", OPENBLAS_NUM_THREADS="1", VECLIB_MAXIMUM_THREADS="1", NUMBA_NUM_THREADS="1")
sys.path.insert(0, "limit"); import numpy as np, hashlib; from referee import mods
D, *order = sys.argv[1:]; m = mods.claimed(128)
for n in order:
    traces = []; keep = m.attempt
    def attempt(z, k): r = keep(z, k); traces.append(np.array(m.trace)); return r
    m.attempt = attempt; r = m.receive(np.load(f"{D}/claimed_{n}.npy")); m.attempt = keep; print(n, r and round(r[1], 4), len(traces), hashlib.sha1(np.concatenate(traces).tobytes()).hexdigest()[:10], [len(t) for t in traces][-4:], np.round(traces[-1][-1], 6), end=" | ")
print()
