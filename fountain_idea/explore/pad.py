"""What can be known of a block's padding before it is read (as native/rx/src/pad.rs).

A block is the text, zero bytes up to the next size in SIZES, all of it masked: so a padding bit equals the mask's bit. The receiver is not told where the
text ends; it weighs every possible end from the soft bits, again after each round of the decoder, and leans the bits after it toward the mask's.
"""
from functools import lru_cache
import numpy as np
from gmsk import known_bits

SIZES = (8, 12, 16, 24, 32, 48, 64, 96, 128, 192, 256, 384, 512, 768, 1024, 1536)      # useful bytes per block
PIN = 30.                                                    # the most the guess may claim


def mask(b):
    """Scrambles a block, differently for each size; twice gives it back. Without it the zeros added at the end make a wrong size look right: all zeros is a message at every size."""
    return (np.frombuffer(b, np.uint8) ^ np.random.default_rng(len(b)).integers(0, 256, len(b), np.uint8)).tobytes()


@lru_cache
def signs(size): return 1. - 2 * np.unpackbits(np.frombuffer(mask(bytes(size)), np.uint8))


class Prior:
    """For one try at one size. l: log odds of 0 for each message bit (checksum included), from the padding alone."""
    def __init__(self, size): self.size, self.below, self.l = size, max((s for s in SIZES if s < size), default=0), np.zeros(8 * size + 24); self.weigh(np.zeros(8 * size))

    def need(self): return len(self.l) - known_bits(self.l)  # bits that still have to come from the signal

    def weigh(self, heard):
        """heard: soft message bits with this prior left out. Every end of the text from below + 1 to size is as likely as any other beforehand; a bit in the padding must be
        the mask's, one in the text is either. Each bit's prior is what the other bits say, not itself."""
        a, n = self.below, 8 * self.size; sign = signs(self.size); own = np.log(2) - np.log1p(np.exp(-np.clip(heard[:n] * sign, -40, 40)))      # how much likelier what was heard is if the bit is the mask's than if it is either
        score = np.r_[np.cumsum(own.reshape(-1, 8).sum(1)[:a:-1])[::-1], 0]                # all bytes from e on are padding, e = below + 1 .. size
        over = np.logaddexp.accumulate(score[::-1])[::-1]; under = np.r_[-np.inf, np.logaddexp.accumulate(score[:-1])]      # the text ends at e or later; at byte j or before, j = below .. size - 1
        self.l[8 * a:n] = sign[8 * a:] * np.minimum(np.logaddexp(0, np.repeat(under - over, 8) - own[8 * a:] + np.log(2)), PIN)
