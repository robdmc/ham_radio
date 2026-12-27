//! Listening for the stop signal: a second of symbols that says "done, I have this message", and for how long the next one should be sent (explore/stop.py).
//!
//! The sender knows whom it sends to and what, so it knows all eight possible replies in advance and listens for those only.
//! Quarter-second pieces, each fitted in step, added by strength. A fit counts only by how far it beats replies nobody would send, tried at the same moment.
use crate::dsp::Loud;
use crate::C32;
use num_complex::Complex;
use rustfft::{Fft, FftPlanner};
use std::sync::Arc;
use tx::cpm::{wave, Cpm};
use tx::npr::Rng;

pub const FS: f64 = 8000.0;
/// Samples per second after thinning.
pub const R: f64 = FS / 15.0;
/// Length of a reply, seconds.
pub const SECS: f64 = 1.0;
/// Hz from the sender: where a reply may be.
pub const SLOTS: [i32; 5] = [0, 500, -500, 1000, -1000];
/// How far a reply may be mistuned, Hz.
pub const OFF: i32 = 4;
/// Odds under which a reply counts as heard.
pub const BAR: f64 = 1e-6;
const PIECE: f64 = 0.25;
const HINTS: usize = 8;
const DECOYS: usize = 8;
const ALL: usize = HINTS + DECOYS;
const NONE: C32 = Complex::new(0.0, 0.0);

/// What the eight hints mean: seconds of signal before the first pause. The shortest is the least a message can take.
pub fn ladder(m: &Cpm) -> [f64; HINTS] { std::array::from_fn(|k| m.first * 1.33f64.powf(k as f64)) }

/// The hint to send when a message like m needs this many seconds.
pub fn hint(m: &Cpm, need: f64) -> usize { ladder(m).iter().take_while(|&&t| t < need).count().min(HINTS - 1) }

/// ln of the gamma function, x > 0 (Lanczos, g = 7, nine terms: about 1e-15).
fn ln_gamma(x: f64) -> f64 {
    const C: [f64; 9] = [0.999_999_999_999_809_9, 676.5203681218851, -1259.1392167224028, 771.323_428_777_653_1, -176.615_029_162_140_6, 12.507343278686905, -0.13857109526572012, 9.984_369_578_019_572e-6, 1.5056327351493116e-7];
    if x < 0.5 { return ln_gamma(x + 1.0) - x.ln(); }
    let x = x - 1.0; let t = x + 7.5; let s = C[0] + (1..9).map(|i| C[i] / (x + i as f64)).sum::<f64>();
    0.5 * (2.0 * std::f64::consts::PI).ln() + (x + 0.5) * t.ln() - t + s.ln()
}

/// The chance that a gamma variable of shape a > 0 exceeds x (scipy.stats.gamma.sf(x, a)); for whole a, the sum of a unit exponential variables.
pub fn gamma_sf(x: f64, a: f64) -> f64 {
    if x.is_nan() { return x; }
    if x <= 0.0 { return 1.0; }
    let front = (a * x.ln() - x - ln_gamma(a)).exp();
    if x < a + 1.0 { // one less the series for the lower part
        let (mut t, mut s, mut n) = (1.0 / a, 1.0 / a, a);
        while t > s * 1e-17 { n += 1.0; t *= x / n; s += t; }
        (1.0 - front * s).max(0.0)
    } else { // continued fraction for the upper part (Lentz)
        if front == 0.0 { return 0.0; }
        let mut b = x + 1.0 - a; let mut c = 1e300; let mut d = 1.0 / b; let mut h = d;
        for i in 1..10000 {
            let k = -(i as f64) * (i as f64 - a); b += 2.0;
            d = k * d + b; if d.abs() < 1e-300 { d = 1e-300; }
            c = b + k / c; if c.abs() < 1e-300 { c = 1e-300; }
            d = 1.0 / d; let e = c * d; h *= e; if (e - 1.0).abs() < 1e-15 { break; }
        }
        front * h
    }
}

/// The turn of a shift by f whole Hz at sample i of 8 kHz.
fn turns(f: i32) -> impl Fn(usize) -> C32 {
    let t: Vec<C32> = (0..8000).map(|i| { let (s, c) = (2.0 * std::f64::consts::PI * i as f64 / FS).sin_cos(); Complex::new(c as f32, s as f32) }).collect();
    let f = f.rem_euclid(8000) as usize; move |i| t[(i % 8000) * f % 8000]
}

fn thin_with(plan: &mut FftPlanner<f32>, y: &[C32], f: f64) -> Vec<C32> {
    let n = y.len(); assert!(n % 15 == 0, "the length must be a multiple of 15"); let k = n / 15; if k == 0 { return vec![]; }
    let mut a = y.to_vec(); plan.plan_fft_forward(n).process(&mut a);
    let mid = (f * n as f64 / FS).round_ties_even() as i64; let half = (k / 2) as i64; let mut z = vec![NONE; k]; let scale = 1.0 / n as f32;
    for q in -half..k as i64 - half { z[q.rem_euclid(k as i64) as usize] = a[(q + mid).rem_euclid(n as i64) as usize] * scale; }
    plan.plan_fft_inverse(k).process(&mut z); z
}

/// 8 kHz -> 533 samples/s around f. The length must be a multiple of 15.
pub fn thin(y: &[C32], f: f64) -> Vec<C32> { thin_with(&mut FftPlanner::new(), y, f) }

/// Running sums of the energy, from 0.
fn sums(z: &[C32]) -> Vec<f64> {
    let mut s = 0.0; std::iter::once(0.0).chain(z.iter().map(|v| { s += v.norm_sqr() as f64; s })).collect()
}

/// Mean over 20 either side, then the most within 60 either side; the ends repeated (scipy's filters, mode "nearest").
fn broad(x: &[f64]) -> Vec<f64> {
    let n = x.len(); let at = |i: isize| x[i.clamp(0, n as isize - 1) as usize];
    let mut s: f64 = (-20..=20).map(at).sum(); let mut m = Vec::with_capacity(n);
    for i in 0..n as isize { m.push(s / 41.0); s += at(i + 21) - at(i - 20); }
    (0..n).map(|i| m[i.saturating_sub(60)..(i + 61).min(n)].iter().fold(0.0, |a: f64, &b| a.max(b))).collect()
}

/// The transforms of all replies at all tunings, for stretches of n samples.
struct Ready { n: usize, fwd: Arc<dyn Fft<f32>>, inv: Arc<dyn Fft<f32>>, t: Vec<C32> }

pub struct Ear { p: usize, q: usize, slots: Vec<i32>, tunings: usize, t: Vec<C32>, plan: FftPlanner<f32>, ready: Vec<Ready>, loud: Loud }

impl Ear {
    /// call, body: the station and message whose "done" is awaited; secs, slots, off: usually SECS, SLOTS, OFF.
    pub fn new(call: &str, body: &[u8], secs: f64, slots: &[i32], off: i32) -> Ear {
        let q = (PIECE * R).round_ties_even() as usize; let p = (secs * R) as usize / q; let mut plan = FftPlanner::new(); let mut t = vec![];
        for k in 0..ALL {
            let mut w = tx::stop::reply(call, body, k as u8, secs); w.resize(w.len() + 600, NONE); w.truncate(w.len() / 15 * 15);
            let s = thin_with(&mut plan, &w, 0.0);
            for f in -off..=off {
                for piece in s[..p * q].chunks_exact(q) {
                    let size = piece.iter().map(|v| v.norm_sqr() as f64).sum::<f64>().sqrt();
                    t.extend(piece.iter().enumerate().map(|(i, v)| { let (b, a) = (2.0 * std::f64::consts::PI * f as f64 * i as f64 / R).sin_cos(); v * Complex::new((a / size) as f32, (b / size) as f32) }));
                }
            }
        }
        Ear { p, q, slots: slots.to_vec(), tunings: (2 * off + 1) as usize, t, plan, ready: vec![], loud: Loud::new(FS) }
    }

    /// Where the transforms for this length are, made if need be.
    fn prepare(&mut self, least: usize) -> usize {
        let n = (least..).find(|&n| { let mut m = n; for d in [2, 3, 5] { while m % d == 0 { m /= d; } } m == 1 }).unwrap();
        if let Some(i) = self.ready.iter().position(|r| r.n == n) { return i; }
        let (fwd, inv) = (self.plan.plan_fft_forward(n), self.plan.plan_fft_inverse(n)); let mut t = vec![NONE; self.t.len() / self.q * n];
        for (a, b) in t.chunks_exact_mut(n).zip(self.t.chunks_exact(self.q)) { a[..self.q].copy_from_slice(b); }
        fwd.process(&mut t); let sc = 1.0 / n as f32; t.iter_mut().for_each(|v| *v = v.conj() * sc);
        self.ready.push(Ready { n, fwd, inv, t }); self.ready.len() - 1
    }

    /// Did a reply start between first and last (seconds into y)? (odds of so good a fit by chance, hint, start in seconds, slot): small odds = heard.
    /// y: 8 kHz, tuned to the sender. notch: take loud narrow signals out first (the usual way). Nothing is heard in a stretch too short for a reply after `first`.
    pub fn hear(&mut self, y: &[C32], first: f64, last: f64, notch: bool) -> (f64, usize, f64, i32) {
        let (p, q, nt) = (self.p, self.q, self.tunings); let mut best = (1.0, 0, 0.0, 0); let y = &y[..y.len() / 15 * 15];
        let a = ((first * R).round_ties_even().max(0.0) as usize).min(y.len()); let room = (y.len() / 15) as i64 - (a + p * q) as i64;
        let len = ((last * R).round_ties_even().min(1e15) as i64 - a as i64 + 1).min(room); if len <= 0 || p == 0 { return best; } let len = len as usize;
        let at = self.prepare(len + p * q); let mut out = vec![];
        for si in 0..self.slots.len() {
            let slot = self.slots[si];
            let z = if notch {
                let turn = turns(-slot); let mut z: Vec<C32> = y.iter().enumerate().map(|(i, v)| v * turn(i)).collect();
                self.loud.run(&z, false, &mut out); z.iter_mut().zip(&out).for_each(|(a, b)| *a -= b); thin_with(&mut self.plan, &z, 0.0)
            } else { thin_with(&mut self.plan, y, slot as f64) };
            let z = &z[a..a + len + p * q]; let e = sums(z); let r = &self.ready[at]; let n = r.n;
            // one over the energy under each piece at each start
            let per: Vec<f32> = (0..p).flat_map(|i| { let e = &e; (0..len).map(move |l| (1.0 / (e[(i + 1) * q + l] - e[i * q + l] + 1e-20)) as f32) }).collect();
            let mut zf = z.to_vec(); zf.resize(n, NONE); r.fwd.process(&mut zf);
            let mut buf = vec![NONE; n]; let mut scratch = vec![NONE; r.inv.get_inplace_scratch_len()];
            let mut fit = vec![0f32; HINTS * nt * len]; let mut mean = vec![0f64; ALL * len]; let mut left = vec![1f64; len]; let mut sum = vec![0f64; len];
            for k in 0..ALL {
                for f in 0..nt {
                    left.fill(1.0); sum.fill(0.0);
                    for i in 0..p {
                        let t = &r.t[((k * nt + f) * p + i) * n..][..n];
                        for ((b, z), t) in buf.iter_mut().zip(&zf).zip(t) { *b = z * t; }
                        r.inv.process_with_scratch(&mut buf, &mut scratch);
                        for ((l, c), e) in left.iter_mut().zip(&buf[i * q..]).zip(&per[i * len..]) { *l *= (1.0 - c.norm_sqr() * e).max(1e-9) as f64; }
                        // one logarithm for several pieces, but not so many that the product runs out of range
                        if i % 16 == 15 || i + 1 == p { for (s, l) in sum.iter_mut().zip(&mut left) { *s -= (q - 1) as f64 * l.ln(); *l = 1.0; } }
                    }
                    for (m, s) in mean[k * len..].iter_mut().zip(&sum) { *m += s / nt as f64; }
                    if k < HINTS { for (o, s) in fit[(k * nt + f) * len..].iter_mut().zip(&sum) { *o = *s as f32; } }
                }
            }
            // what a wrong reply scores around each moment: the mean over all replies but the best one, 1 per piece on noise
            let usual: Vec<f64> = (0..len).map(|l| { let v = (0..ALL).map(|k| mean[k * len + l]); let top = v.clone().fold(0.0, f64::max); (v.sum::<f64>() - top) / (ALL - 1) as f64 / p as f64 }).collect();
            let per: Vec<f64> = broad(&usual).iter().map(|g| (1.1 * g).max(1.0)).collect();
            let mut top = (-1.0, 0);
            for (i, row) in fit.chunks_exact(len).enumerate() { for l in 0..len { let v = row[l] as f64 / per[l]; if v > top.0 { top = (v, i * len + l); } } }
            let odds = (gamma_sf(top.0, p as f64) * (fit.len() * self.slots.len()) as f64).min(1.0);
            if odds < best.0 { best = (odds, top.1 / len / nt, (a + top.1 % len) as f64 / R, slot); }
        }
        best
    }
}

/// Is this known signal w in y, starting at y's start? Odds of so good a fit by chance, judged like Ear against wrong signals. slack: seconds of timing error, usually .004.
pub fn going(y: &[C32], w: &[C32], slack: f64) -> f64 {
    let n = w.len().min(y.len()) / 15 * 15; let q = (PIECE * R).round_ties_even() as usize; let k = n / 15; let p = k / q; if p == 0 { return 1.0; }
    let mut plan = FftPlanner::new(); let z = thin_with(&mut plan, &y[..n], 0.0); let reach = (slack * R) as i64;
    let v: Vec<Vec<C32>> = (-reach..reach + 3).map(|l| (0..p * q).map(|i| z[(i as i64 + l).rem_euclid(k as i64) as usize]).collect()).collect();
    let turn: Vec<Vec<C32>> = (-3..=3).map(|f| (0..q).map(|i| { let (s, c) = (-2.0 * std::f64::consts::PI * f as f64 * i as f64 / R).sin_cos(); Complex::new(c as f32, s as f32) }).collect()).collect();
    let tries = v.len() * turn.len();
    // the fit of s at every start and tuning: (their sum, the best)
    let fits = |s: &[C32]| {
        let (mut all, mut top) = (0f64, 0f64);
        for v in &v {
            let mut j = vec![0f64; turn.len()];
            for (v, s) in v.chunks_exact(q).zip(s.chunks_exact(q)) {
                let x: Vec<C32> = v.iter().zip(s).map(|(a, b)| a * b.conj()).collect(); let size = |v: &[C32]| v.iter().map(|v| v.norm_sqr() as f64).sum::<f64>(); let e = size(v) * size(s) + 1e-20;
                for (j, t) in j.iter_mut().zip(&turn) { let c: C32 = x.iter().zip(t).map(|(a, b)| a * b).sum(); *j -= (q - 1) as f64 * (1.0 - c.norm_sqr() as f64 / e).max(1e-9).ln(); }
            }
            for j in j { all += j; top = top.max(j); }
        }
        (all, top)
    };
    // other signals like ours, for what a wrong guess scores
    let mut rng = Rng::new(3); let mut all = 0.0;
    for _ in 0..8 { let v: Vec<u8> = rng.integers_vec(0, 8, n / 30 + 2).iter().map(|&x| x as u8).collect(); all += fits(&thin_with(&mut plan, &wave(&v)[..n], 0.0)).0; }
    let usual = (1.1 * all / (8 * tries) as f64 / p as f64).max(1.0);
    (gamma_sf(fits(&thin_with(&mut plan, &w[..n], 0.0)).1 / usual, p as f64) * tries as f64).min(1.0)
}
