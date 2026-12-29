#!/bin/sh
# first look on the tuning seeds (seed0 1000), white noise, 12 trials a cell
B="uv run --with numba --with numpy --with scipy python limit/bench.py --trials 12 --seed0 1000 --jobs 1 --out limit/dense/tune.jsonl"
$B --modem 8hs2-patient --channel awgn --snr=-6,0,6
$B --modem dense.modems:f22 --channel awgn --snr=-6,0,6
$B --modem dense.modems:f22w --channel awgn --snr=-6,0,6
$B --modem dense.modems:p16 --channel awgn --snr=0,6
$B --modem dense.modems:raw22 --channel awgn --snr=0,6
