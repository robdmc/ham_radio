"""Our own modems, scored next to VARA, DATAC and Data2G by compare.py. Add a class, list it in MODEMS, then

  uv run explore/compare.py RECORDING.wav [...] --modes mine,500/5,n10-qpsk-r1/3 --path measured,simulated-even

A modem needs only:
  bytes          useful bytes per frame (checksums and other overhead don't count)
  seconds        airtime of a whole frame, everything included
  send(body)     complex baseband at 8 kHz, centred on 0 Hz; any level, compare.py evens the average power
  receive(y)     what came back: bytes, or None if unsure. For an endless code: (bytes, seconds of signal it needed)

receive gets 8 kHz complex baseband, tuned to within 5 Hz, with the frame starting within 5 ms of LEAD plus the path's own
delay (up to about 10 ms). Everything else on the band is in there too, so filter it. It is never told the body, SNR or path.
A wrong answer counts as a miss and shows in the "wrong" column: use a checksum. For an endless code, `seconds` is where the
sender gives up, and compare.py reruns receive on audio cut off at the claimed time, so the claim must hold.
"""
import numpy as np

LEAD = .25


def near(y, half, fs=8000):
    """Keep only +-half Hz."""
    Y = np.fft.fft(y); Y[abs(np.fft.fftfreq(len(y), 1 / fs)) > half] = 0; return np.fft.ifft(Y)


def _gmsk(*a, **k):
    import gmsk; return gmsk.Gmsk(*a, **k)


def _tones(*a, **k):
    import cpm; return cpm.Cpm(*a, **k)


MODEMS = {"tones8-128": lambda: _tones(128, 16.), "tones8-32": lambda: _tones(32, 8.), "gmsk-128": lambda: _gmsk(128, 16.)}       # useful bytes, seconds until the sender gives up


# ---------------------------------------------------------------- known answers, used by compare.py --check

class Tones:
    """Eight tones, no coding, read by energy: its error rate is known exactly. Returns raw symbols, so 'bytes' here are symbols."""
    bytes, sps = 200, 128; seconds = bytes * sps / 8000

    def send(self, body): return np.exp(2j * np.pi * np.cumsum(np.repeat((np.frombuffer(body, np.uint8) % 8 - 3.5) * 62.5, self.sps)) / 8000)

    def symbols(self, y, start=LEAD):
        i = round(start * 8000); z = y[i:i + self.bytes * self.sps].reshape(-1, self.sps)
        return abs(z @ np.exp(-2j * np.pi * np.outer(np.arange(self.sps), (np.arange(8) - 3.5) * 62.5) / 8000)).argmax(1)

    @staticmethod
    def expected(snr):
        from math import comb
        e = 10 ** (snr / 10) * 3000 * Tones.sps / 8000; return sum((-1) ** (n + 1) * comb(7, n) / (n + 1) * np.exp(-n / (n + 1) * e) for n in range(1, 8))


class Datac3:
    """Stock DATAC3 through this slot: must score as the built-in one does. copies > 1 makes the simplest endless code."""
    def __init__(self, copies=1):
        import datac
        self.m = datac.Mode("DATAC3"); self.copies, self.bytes, self.seconds = copies, self.m.bytes - 2, copies * self.m.n / 8000

    def send(self, body): return np.tile(self.m.packet(body), self.copies)

    def receive(self, y):
        import datac
        for k in range(self.copies):
            a = datac.cut(y, 8000, 0, LEAD + k * self.m.n / 8000, self.m); body = None if a is None else self.m.decode(a)
            if body: return body, (k + 1) * self.m.n / 8000


CHECKS = {"slot-DATAC3": Datac3, "slot-DATAC3x4": lambda: Datac3(4)}
