//! The whole band at once: split into channels 1.6 kHz apart, each sampled 3,200 times a second and kept for some seconds.
//! Everything else (the search for new signals, the receivers of signals found) reads these channels, so its cost does not depend on how wide the input is.
use crate::C32;
use num_complex::Complex;
use rustfft::{Fft, FftPlanner};
use std::sync::Arc;

pub const CH_RATE: f64 = 3200.0; // samples per second in a channel
pub const CH_STEP: f64 = 1600.0; // Hz between channels
const TAPS: usize = 8; // filter length, in channels' worth of input samples

/// Kaiser-windowed low-pass, gain 1 at 0 Hz: passes to `pass` Hz, stops from `stop` Hz (about 80 dB down).
pub fn lowpass(taps: usize, pass: f64, stop: f64, fs: f64) -> Vec<f32> {
    let beta = 7.86f64; let fc = (pass + stop) / 2.0 / fs; let mid = (taps - 1) as f64 / 2.0; let pi = std::f64::consts::PI;
    let i0 = |x: f64| { let (mut s, mut t, mut k) = (1.0, 1.0, 1.0); while t > 1e-12 * s { t *= (x / 2.0 / k).powi(2); s += t; k += 1.0; } s };
    let mut h: Vec<f64> = (0..taps).map(|i| {
        let x = i as f64 - mid; let s = if x == 0.0 { 2.0 * fc } else { (2.0 * pi * fc * x).sin() / (pi * x) };
        s * i0(beta * (1.0 - (x / mid).powi(2)).max(0.0).sqrt()) / i0(beta)
    }).collect();
    let sum: f64 = h.iter().sum(); h.iter_mut().for_each(|v| *v /= sum);
    h.into_iter().map(|v| v as f32).collect()
}

pub struct Band {
    pub fs: f64, pub n: usize, hop: usize, proto: Vec<f32>, fft: Arc<dyn Fft<f32>>, input: Vec<C32>, fill: usize, work: Vec<C32>, scratch: Vec<C32>,
    pub chans: Vec<usize>,   // FFT index of each channel kept, lowest frequency first
    pub freq: Vec<f64>,      // Hz from the middle of the input
    pub ring: Vec<Vec<C32>>, // the last `keep` samples of each channel
    pub keep: usize, pub count: usize, // channel samples made so far
}

impl Band {
    /// fs: input samples per second (a multiple of 1,600); lo..hi: the part of the band wanted, Hz from the middle; secs: seconds of each channel kept.
    pub fn new(fs: f64, lo: f64, hi: f64, secs: f64) -> Band {
        let n = (fs / CH_STEP).round() as usize; assert!((n as f64 * CH_STEP - fs).abs() < 1e-6 && n % 2 == 0, "sample rate must be a multiple of 3,200");
        let proto = lowpass(TAPS * n, 1100.0, 2100.0, fs);
        let mut ch: Vec<(f64, usize)> = (0..n).map(|c| (if c < n / 2 { c as f64 } else { c as f64 - n as f64 } * CH_STEP, c)).filter(|&(f, _)| f >= lo - CH_STEP / 2.0 && f <= hi + CH_STEP / 2.0 && f.abs() < fs / 2.0 - 1200.0).collect();
        ch.sort_by(|a, b| a.0.partial_cmp(&b.0).unwrap());
        let keep = (secs * CH_RATE) as usize;
        Band { fs, n, hop: n / 2, proto, fft: FftPlanner::new().plan_fft_forward(n), input: vec![Complex::new(0.0, 0.0); 2 * TAPS * n], fill: 0, work: vec![Complex::new(0.0, 0.0); n], scratch: vec![Complex::new(0.0, 0.0); n],
               chans: ch.iter().map(|c| c.1).collect(), freq: ch.iter().map(|c| c.0).collect(), ring: vec![vec![Complex::new(0.0, 0.0); keep]; ch.len()], keep, count: 0 }
    }

    /// Seconds into the input of channel sample k (the middle of what it was made from).
    pub fn time(&self, k: f64) -> f64 { (k * self.hop as f64 + (TAPS * self.n) as f64 / 2.0) / self.fs }

    /// Channel sample k of channel c, if still kept.
    #[inline(always)]
    pub fn at(&self, c: usize, k: usize) -> C32 { self.ring[c][k % self.keep] }

    /// Take more input; channel samples appear in the rings. Returns how many channel samples there are now.
    pub fn push(&mut self, x: &[C32]) -> usize {
        let (n, len) = (self.n, TAPS * self.n); let mut x = x;
        while !x.is_empty() {
            // input is a window of `len` samples that slides by hop; kept in a buffer twice as long so it is always one piece
            let room = (self.input.len() - self.fill).min(x.len()); self.input[self.fill..self.fill + room].copy_from_slice(&x[..room]); self.fill += room; x = &x[room..];
            let mut start = 0;
            while self.fill - start >= len {
                let w = &self.input[start..start + len];
                for r in 0..n { let mut acc = Complex::new(0f32, 0f32); for p in 0..TAPS { acc += w[r + p * n] * self.proto[r + p * n]; } self.work[r] = acc; }
                self.fft.process_with_scratch(&mut self.work, &mut self.scratch);
                let odd = self.count % 2 == 1; let at = self.count % self.keep;
                for (i, &c) in self.chans.iter().enumerate() { let v = self.work[c]; self.ring[i][at] = if odd && c % 2 == 1 { -v } else { v }; }
                self.count += 1; start += self.hop;
            }
            self.input.copy_within(start..self.fill, 0); self.fill -= start;
        }
        self.count
    }
}
