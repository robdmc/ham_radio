//! Small signal-processing pieces: the band filter, the remover of loud narrow spots, running means.
use crate::C32;
use num_complex::Complex;
use rustfft::{Fft, FftPlanner};
use std::sync::Arc;

/// scipy.signal.firwin(taps, cutoff, fs=fs): Hamming-windowed low-pass, gain 1 at 0 Hz.
pub fn firwin(taps: usize, cutoff: f64, fs: f64) -> Vec<f32> {
    let fc = cutoff / (fs / 2.0); let mid = (taps - 1) as f64 / 2.0; let pi = std::f64::consts::PI;
    let mut h: Vec<f64> = (0..taps).map(|i| {
        let x = i as f64 - mid; let s = if x == 0.0 { fc } else { (pi * fc * x).sin() / (pi * x) };
        s * (0.54 - 0.46 * (2.0 * pi * i as f64 / (taps - 1) as f64).cos())
    }).collect();
    let sum: f64 = h.iter().sum(); h.iter_mut().for_each(|v| *v /= sum);
    h.into_iter().map(|v| v as f32).collect()
}

/// Mean of x over half samples either side, fewer at the ends (gmsk.smooth).
pub fn smooth(x: &[f32], half: usize, out: &mut Vec<f32>) {
    let n = x.len(); let mut c = Vec::with_capacity(n + 1); let mut s = 0f64; c.push(0f64);
    for &v in x { s += v as f64; c.push(s); }
    out.clear();
    for i in 0..n { let lo = i.saturating_sub(half); let hi = (i + half + 1).min(n); out.push(((c[hi] - c[lo]) / (hi - lo) as f64) as f32); }
}

/// The part of a signal in narrow spots that stand far above their surroundings: other people's carriers and keying (cpm.loud).
/// Half-second pieces, 2 Hz steps, within 400 Hz of the middle. Pieces sit on a fixed grid from the start, so finished ones can be kept as the signal grows.
pub struct Loud { n: usize, fwd: Arc<dyn Fft<f32>>, inv: Arc<dyn Fft<f32>>, win: Vec<f32>, band: Vec<usize>, pub done: Vec<C32>, frames: usize, over: f32 }

impl Loud {
    pub fn new(rate: f64) -> Loud {
        let n = (rate / 2.0) as usize / 2 * 2; let mut pl = FftPlanner::new();
        let win = (0..n).map(|i| (std::f32::consts::PI * i as f32 / n as f32).sin()).collect();
        // bins within 400 Hz, in order of frequency
        let mut band = vec![]; let step = rate / n as f64;
        for k in (n / 2)..n { if ((n - k) as f64 * step) < 400.0 { band.push(k); } }
        for k in 0..n / 2 { if (k as f64 * step) < 400.0 { band.push(k); } }
        Loud { n, fwd: pl.plan_fft_forward(n), inv: pl.plan_fft_inverse(n), win, band, done: vec![], frames: 0, over: 8.0 }
    }

    fn frame(&self, e: &[C32], f: usize, buf: &mut [C32], p: &mut Vec<f32>, sorted: &mut Vec<f32>) {
        // frame f covers samples (f - 1) * hop .. (f + 1) * hop
        let n = self.n; let hop = n / 2;
        for i in 0..n { let at = (f * hop + i) as isize - hop as isize; buf[i] = if at >= 0 && (at as usize) < e.len() { e[at as usize] * self.win[i] } else { Complex::new(0.0, 0.0) }; }
        self.fwd.process(buf);
        let nb = self.band.len(); p.clear(); p.extend(self.band.iter().map(|&k| buf[k].norm_sqr()));
        let mut keep = vec![Complex::new(0f32, 0f32); nb];
        // running median of 61 neighbours (the ends repeated): a sorted window, one out and one in per step
        let at = |j: isize| p[j.clamp(0, nb as isize - 1) as usize];
        sorted.clear(); sorted.extend((-30..=30).map(|t| at(t))); sorted.sort_unstable_by(|a, b| a.partial_cmp(b).unwrap());
        for j in 0..nb {
            if j > 0 {
                let (gone, come) = (at(j as isize - 31), at(j as isize + 30));
                if gone != come {
                    let i = sorted.partition_point(|&v| v < gone); let k = sorted.partition_point(|&v| v < come);
                    if k > i { sorted.copy_within(i + 1..k, i); sorted[k - 1] = come; } else { sorted.copy_within(k..i, k + 1); sorted[k] = come; }
                }
            }
            let near = sorted[30] / std::f32::consts::LN_2 + 1e-30;
            keep[j] = buf[self.band[j]] * (1.0 - self.over * near / p[j].max(1e-30)).max(0.0);
        }
        buf.iter_mut().for_each(|v| *v = Complex::new(0.0, 0.0));
        for j in 0..nb { buf[self.band[j]] = keep[j]; }
        self.inv.process(buf);
        let sc = 1.0 / n as f32; for i in 0..n { buf[i] *= self.win[i] * sc; }
    }

    /// The loud part of e (all of it so far), into out. `grow`: e only ever gets longer between calls, so finished pieces are reused.
    pub fn run(&mut self, e: &[C32], grow: bool, out: &mut Vec<C32>) {
        let n = self.n; let hop = n / 2; let len = e.len();
        if !grow { self.done.clear(); self.frames = 0; }
        let total = len / hop + 2; // frames that touch the signal
        let full = (len / hop).min(total); // frames that can no longer change: (f + 1) * hop <= len
        let mut buf = vec![Complex::new(0f32, 0f32); n]; let (mut p, mut s) = (vec![], vec![]);
        // done holds the sum of frames 0..self.frames, laid out from sample -hop
        while self.frames < full {
            let f = self.frames; self.frame(e, f, &mut buf, &mut p, &mut s);
            if self.done.len() < (f + 2) * hop { self.done.resize((f + 2) * hop, Complex::new(0.0, 0.0)); }
            for i in 0..n { self.done[f * hop + i] += buf[i]; }
            self.frames += 1;
        }
        let mut acc = self.done.clone(); acc.resize((total + 1) * hop, Complex::new(0.0, 0.0));
        for f in self.frames..total { self.frame(e, f, &mut buf, &mut p, &mut s); for i in 0..n { acc[f * hop + i] += buf[i]; } }
        out.clear(); out.extend_from_slice(&acc[hop..hop + len]);
    }
}
