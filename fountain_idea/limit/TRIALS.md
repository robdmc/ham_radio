# Trials: pushing the 8-tone modem toward the Shannon limit

Branch `shannon-limit`, started 2026-12-28 22:00 EST. Append-only log of every trial, kept apart from dnote
(dnote is read-only for this work). Newest entries at the bottom. One entry per trial:

    ## HH:MM  track  short title
    what was tried, the command that reproduces it, the numbers, the verdict (win / loss / inconclusive), what it suggests next

Rules for everyone writing here: append with a single `cat >> limit/TRIALS.md <<'EOF'` per entry; never rewrite
or reorder the file; quote the SNR in 3 kHz; quote both 26 dB width readings when the signal's shape changes.

## 22:10  orchestrator  constraints as set by the owner
Peak envelope power is the transmitter limit (added by the owner at the start): shapes whose power varies are
allowed but are judged at equal peak power. Width stays at 500 Hz by the 26 dB rule. Shared brief: `limit/CONTEXT.md`.
Earlier scratch scripts (white-noise runner, bit-at-a-time rates, phase-wrap) copied to `limit/scratch/`.

