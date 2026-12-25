"""Makes the reference signals data2g.py needs, using Data2G's own Python code. Run by setup.sh, once per Data2G version.

  PYTHONPATH=vendor/data2g-0.6 python -P data2g_bursts.py OUT.npz

Saves broadcast bursts in many modes ("MODE#n") and the fixed opening each sync family shares ("T:FAMILY"),
as complex baseband at 8 kHz, unit power.
"""
import sys
import numpy as np
from scipy.signal import hilbert
from data2g import config, cpm
from data2g.arq import phy
from data2g.kisslink import KissLink

MODES = ["qpsk-r1/5", "16qam-r1/2", "w48-qpsk-r1/3", "w48-16qam-r1/2", "n10-qpsk-r1/5", "n10-16qam-r1/2",
         "n4-qpsk-r1/5", "n4-qpsk-r1/2"] + list(cpm.SPECS)
rng, out, families = np.random.default_rng(1), {}, {}
address = lambda call, end: bytes(ord(c) << 1 for c in call.ljust(6)) + end
for mode in MODES:
    for n, size in enumerate((45, 30)):
        link = KissLink(broadcast=mode)
        link.enqueue(address("APRS", b"\x60") + address(f"TEST{n}", b"\x61") + b"\x03\xf0" + rng.bytes(size))
        x = phy.tx_audio(link.next_burst())
        z = hilbert(x) * np.exp(-2j * np.pi * 1500 * np.arange(len(x)) / 8000)
        out[f"{mode}#{n}"] = z = (z / np.sqrt(np.mean(abs(z) ** 2))).astype(np.complex64)
        family = cpm.SPECS[mode].grid if mode in cpm.SPECS else config.SUBMODES[mode].sync_band
        families.setdefault(family, []).append(z)
for family, bursts in families.items():      # the opening is as far as every burst of the family agrees, in 10 ms steps
    end = 0
    while end + 80 <= min(map(len, bursts)):
        a, *others = [z[end:end + 80] for z in bursts]
        same = min(abs(np.vdot(a, b)) / (np.linalg.norm(a) * np.linalg.norm(b) + 1e-9) for b in others)
        if np.mean(abs(a) ** 2) > .01 and same < .97: break
        end += 80
    out["T:" + family] = bursts[0][:end]
np.savez(sys.argv[1], **out)
