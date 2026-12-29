#!/bin/bash
# looped turbo code on the model: schedule, damping of what is fed back, a search that claims 1.4 x too much (as the receiver's 3-samples-a-symbol front end does)
cd /Users/rob/rob/repos/ham_radio/fountain_idea/limit/iterate
R="uv run --with numba --with numpy --with scipy python sim.py"
for o in "loops=20 rounds=2" "loops=30 rounds=1" "loops=20 rounds=3" "loops=10 damp=.8" "loops=10 sharp=1.4" "loops=30 rounds=1 damp=.8"; do $R -15 24 5 turboL gray $o quiet | grep RESULT; done
for o in "loops=30 rounds=1" "loops=10 sharp=1.4"; do $R -12 24 5 turboL gray $o quiet | grep RESULT; done
$R 0 24 5 rep gray 1:1 quiet | grep RESULT
$R -9 24 5 rep gray 1:1 quiet | grep RESULT
