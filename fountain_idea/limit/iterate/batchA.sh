#!/bin/bash
# baselines on the model: today's turbo code, one pass and looped, 24 messages a point, fresh seed 5
cd /Users/rob/rob/repos/ham_radio/fountain_idea/limit/iterate
R="uv run --with numba --with numpy --with scipy python sim.py"
for snr in -15 -12 -9 0; do for d in turbo1 turboL; do $R $snr 24 5 $d gray quiet | grep RESULT; done; done
for lab in natural msp anti; do $R -15 24 5 turboL $lab quiet | grep RESULT; done
$R -12 24 5 turboL natural quiet | grep RESULT
