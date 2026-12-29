#!/bin/bash
# step-named signal + unequal repetition, profiles from the fit at each SNR, 24 messages a point, fresh seed 5
cd /Users/rob/rob/repos/ham_radio/fountain_idea/limit/iterate
R="uv run --with numba --with numpy --with scipy python sim.py"
P15=3:.456,10:.344,20:.116,2:.037,8:.025,1:.02
$R -15 24 5 rep gray $P15 quiet | grep RESULT
$R -12 24 5 rep gray 2:.212,3:.265,6:.372,8:.151 quiet | grep RESULT
$R -12 24 5 rep natural 2:.469,3:.111,6:.034,8:.386 quiet | grep RESULT
$R -9 24 5 rep gray 1:.012,3:.849,4:.139 quiet | grep RESULT
$R -9 24 5 rep natural 2:.482,4:.514 quiet | grep RESULT
$R -15 24 5 rep natural 2:.19,3:.09,8:.15,20:.075,24:.03 quiet | grep RESULT
# one fixed profile (the -15 dB one) heard at other strengths: what an endless stream with fixed weights does
$R -12 24 5 rep gray $P15 quiet | grep RESULT
$R -9 24 5 rep gray $P15 quiet | grep RESULT
# plain equal repetition
for snr in -15 -12 -9; do $R $snr 24 5 rep gray 1:1 quiet | grep RESULT; done
