"""Today's transmitted signal, better listener: receiver-side changes only."""
from final.modem import build
def ruleskip(size): return build(size, "rule", "skip")                  # new give-up rule and skipping
def rx(size): return build(size, "rule", "passes", "skip", "weak")      # ... plus more passes and the weak-signal loop
