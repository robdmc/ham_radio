//! The receiver for one signal whose place is roughly known (cpm.py: Cpm.tune, cut, listen, begin, attempt; talk.py: fits, worth).
use crate::dsp::{smooth, Loud};
use crate::pad::{Pad, Prior, FIRST, RISE, START, WORTH};
use crate::path::PathFit;
use crate::phase::{believed, Search, SPR};
use crate::turbo::{known_bits, Turbo};
use crate::C32;
use num_complex::Complex;
use tx::code::crc24;
use tx::cpm::{Cpm, B, M};

pub const R: f64 = 800.0; // receiver samples per second
const D: usize = 5; // echo copies fitted: -2..2 receiver samples from the middle
const TAP0: i32 = -2;
const REACH: usize = 120; // .15 s

/// The filtered signal of one station, tone 0 at 0 Hz, as it keeps arriving.
pub struct Stream {
    pub u: Vec<C32>,
    pub rate: f64,     // samples per second
    pub per_r: usize,  // samples per receiver sample
    pub origin: usize, // sample of the first receiver sample if the signal starts exactly where expected
    pub lag_step: usize,
}

impl Stream {
    fn lags(&self) -> Vec<i32> {
        let s = self.lag_step as f64 / self.rate; let lo = (-0.006 / s).round() as i32; let n = (0.0225 / s).round() as i32 + 1;
        (0..n).map(|i| (lo + i) * self.lag_step as i32).collect()
    }
}

#[derive(Clone, Default)]
pub struct State { noise: Vec<f32>, strength: Vec<f32>, power: [f32; D], set: bool }

impl State {
    /// Mean fitted signal power and noise power over the last three seconds.
    pub fn mean_strength(&self) -> f32 { let n = self.strength.len(); let a = n.saturating_sub(2400); self.strength[a..].iter().sum::<f32>() / (n - a).max(1) as f32 }
    pub fn mean_noise(&self) -> f32 { let n = self.noise.len(); let a = n.saturating_sub(2400); self.noise[a..].iter().sum::<f32>() / (n - a).max(1) as f32 }
}

/// What is kept of a first look while the signal grows: everything far enough from the end that more signal no longer changes it.
#[derive(Default)]
pub struct Settled { n: usize, tuning: (f32, i32), q: Vec<[f32; M]>, noise: Vec<f32>, strength: Vec<f32>, heard: Vec<C32>, power: [f32; D] }

fn env(name: &str, default: usize) -> usize { std::env::var(name).ok().and_then(|v| v.parse().ok()).unwrap_or(default) }
/// Symbols before the end that are not yet settled, and symbols of the settled part gone over again so that the new part joins on smoothly.
fn tail() -> usize { static V: std::sync::OnceLock<usize> = std::sync::OnceLock::new(); *V.get_or_init(|| env("TAIL", 400)) }
fn back() -> usize { static V: std::sync::OnceLock<usize> = std::sync::OnceLock::new(); *V.get_or_init(|| env("BACK", 267)) }

/// What a first look gives (Cpm.begin).
pub struct Begun { pub raw: Vec<C32>, pub p: Vec<[f32; M]>, pub prior: Vec<[f32; M]>, pub q: Vec<[f32; M]>, pub state: State, pub heard: Vec<C32>, pub tuning: (f32, i32), pub n: usize }

const FAINT: f64 = 200.0; // a first look that hears fewer bits than this per second of signal calls for the gentler loop (Receiver::weak)
const HEARD: [f64; 3] = [0.4, 0.8, 0.9]; // there, the least share of the bits needed that must have been heard at passes 1, 3 and 5
const DAMP: f32 = 0.8;    // and how much of what the decoder says is passed on

pub struct Receiver {
    fit: PathFit, search: Search, pub turbo: Turbo, loud_a: Loud, loud_r: Loud, kept: Settled, pub last: [f64; 6],
    pub piecewise: bool, // a first look on a growing signal goes over the last few seconds only
    pub honest: f32,     // how firmly soft bits that claim too much are scaled down before decoding (0: left as they are)
    pub thrifty: bool,   // give a full try up early when it is not getting anywhere
    pub weak: bool,      // a weak signal gets a gentler loop, more passes and more patience (see `attempt`)
    pub pad: Pad,        // what the decoder is told of the padding (Guess: it works out where the padding starts)
    pub sent: Vec<u8>,   // the block really sent: only for Pad's oracle and checks
    pub loose: u8,       // which gates count only the bits the prior does not supply as still needed (pad::FIRST and so on, added up)
    pub checks: usize, pub passes: usize, // checksums looked at in full tries, and those that fitted
    needs: Vec<(usize, f64)>, sys: Vec<f32>, // by size: bits needed before anything is heard; the message bits as the last size test took them
    pub step: f64,       // each try has this much more signal than the last

    s: Vec<C32>, sm: Vec<C32>, h: Vec<C32>, w: Vec<f32>, heard: Vec<C32>, quiet: Vec<C32>, tmp: Vec<f32>, tmp2: Vec<f32>,
    pub clock: [f64; 8],
}

/// The symbols as the next refinement of the path takes them: what was heard, half believed, on top of what was known before.
fn sharpened(q: &[[f32; M]], prior: &[[f32; M]]) -> Vec<[f32; M]> {
    q.iter().zip(prior).map(|(q, prior)| { let mut r = [0f32; M]; let mut s = 0f32; for i in 0..M { r[i] = q[i].sqrt() * prior[i]; s += r[i]; } for v in r.iter_mut() { *v /= s; } r }).collect()
}

fn now() -> std::time::Instant { std::time::Instant::now() }
pub fn debug() -> bool { static D: std::sync::OnceLock<bool> = std::sync::OnceLock::new(); *D.get_or_init(|| std::env::var("FOUNTAIN_DEBUG").is_ok()) }

impl Receiver {
    pub fn new(rate: f64) -> Receiver {
        Receiver { fit: PathFit::default(), search: Search::default(), turbo: Turbo::new(), loud_a: Loud::new(rate), loud_r: Loud::new(R), kept: Settled::default(), piecewise: false, honest: 0.5, thrifty: true, weak: true, pad: Pad::default(), sent: vec![], loose: START, checks: 0, passes: 0, needs: vec![], sys: vec![], step: 1.05, last: [0.0; 6], s: vec![], sm: vec![], h: vec![], w: vec![], heard: vec![], quiet: vec![], tmp: vec![], tmp2: vec![], clock: [0.0; 8] }
    }

    /// Tuning error (Hz) and timing (stream samples) from the known runs: half-second pieces added in step, then by strength.
    fn tune(&mut self, m: &Cpm, st: &Stream, y: &[C32], n: usize) -> (f32, i32) {
        let p: Vec<[f32; M]> = (0..n).map(|k| if m.known[k] { let mut r = [0.0; M]; r[m.v[k] as usize] = 1.0; r } else { [1.0 / M as f32; M] }).collect();
        believed(&p, &mut self.s);
        let pc = 2 * SPR; let q = self.s.len() / pc; let lags = st.lags();
        let fr: Vec<f32> = (0..53).map(|i| -6.5 + 0.25 * i as f32).collect();
        // pieces of two symbols that hold known signal
        let mut keep = vec![]; let mut t = vec![];
        for i in 0..q {
            let mut any = false;
            for j in 0..pc { let v = &mut self.s[i * pc + j]; if v.norm_sqr() > 0.5 { any = true; } else { *v = Complex::new(0.0, 0.0); } }
            if any { keep.push(i); t.push((i as f64 + 0.5) * pc as f64 / R); }
        }
        if keep.is_empty() { return (0.0, 0); }
        let np = keep.len(); let last = t[np - 1];
        // windows of half a second, every quarter: piece ranges
        let mut win = vec![]; let mut a = 0.0;
        while a < last { let lo = t.partition_point(|&x| x < a); let hi = t.partition_point(|&x| x < a + 0.5); win.push((lo, hi)); a += 0.25; }
        let nl = lags.len(); let nf = fr.len(); let mut j = vec![0f32; nl * nf];
        let mut c = vec![Complex::new(0f32, 0f32); np]; let mut cs = vec![Complex::new(0f32, 0f32); np + 1];
        let turn: Vec<Vec<C32>> = fr.iter().map(|&f| t.iter().map(|&x| { let ph = -2.0 * std::f64::consts::PI * f as f64 * x; Complex::new(ph.cos() as f32, ph.sin() as f32) }).collect()).collect();
        for (li, &lag) in lags.iter().enumerate() {
            for (ci, &i) in keep.iter().enumerate() {
                let mut acc = Complex::new(0f32, 0f32);
                for jj in 0..pc { let mm = i * pc + jj; let idx = st.origin as i64 + (mm * st.per_r) as i64 + lag as i64; if idx >= 0 && (idx as usize) < y.len() { acc += y[idx as usize] * self.s[mm].conj(); } }
                c[ci] = acc;
            }
            for fi in 0..nf {
                let tr = &turn[fi];
                for ci in 0..np { cs[ci + 1] = cs[ci] + c[ci] * tr[ci]; }
                let mut s = 0f32; for &(lo, hi) in &win { s += (cs[hi] - cs[lo]).norm_sqr(); }
                j[li * nf + fi] = s;
            }
        }
        let (mut bi, mut bf, mut best) = (0usize, 0usize, f32::MIN);
        for li in 0..nl { for fi in 0..nf {
            let mut u = 0f32; for l2 in li.saturating_sub(4)..(li + 5).min(nl) { u += j[l2 * nf + fi]; }
            if u > best { best = u; bi = li; bf = fi; }
        } }
        let mut all = j.clone(); all.sort_by(|a, b| a.partial_cmp(b).unwrap()); let med = if all.len() % 2 == 1 { all[all.len() / 2] } else { 0.5 * (all[all.len() / 2 - 1] + all[all.len() / 2]) };
        let (mut sp, mut sl) = (0f64, 0f64);
        for li in bi.saturating_sub(8)..(bi + 9).min(nl) { let p = (j[li * nf + bf] - med).max(0.0) as f64; sp += p; sl += p * lags[li] as f64; }
        let lag = if sp > 0.0 { (sl / sp.max(1e-12)).round_ties_even() as i32 } else { lags[bi] };
        (fr[bf], lag)
    }

    fn cut(st: &Stream, y: &[C32], n: usize, tuning: (f32, i32), out: &mut Vec<C32>) {
        out.clear(); let start = st.origin as i64 + tuning.1 as i64;
        for i in 0..(n + 1) * SPR {
            let idx = start + (i * st.per_r) as i64; if idx as usize >= y.len() { break; }
            let ph = -2.0 * std::f64::consts::PI * tuning.0 as f64 * i as f64 / R;
            out.push(if idx >= 0 { y[idx as usize] * Complex::new(ph.cos() as f32, ph.sin() as f32) } else { Complex::new(0.0, 0.0) });
        }
    }

    /// One look at the signal (Cpm.listen). p: what is believed of each phase; prior: the part that did not come from listening.
    fn listen(&mut self, z: &[C32], p: &[[f32; M]], prior: &[[f32; M]], state: &mut State, heard: bool, q: &mut Vec<[f32; M]>) {
        let nn = z.len(); let total = z.iter().map(|v| v.norm_sqr() as f64).sum::<f64>() as f32 / nn as f32;
        if !state.set { state.noise = vec![total / 2.0; nn]; state.strength = vec![total / 2.0; nn]; state.power = [total / D as f32 / 2.0; D]; state.set = true; }
        let t0 = now();
        believed(p, &mut self.s); self.s.resize(nn + 8, Complex::new(0.0, 0.0));
        self.clock[0] += t0.elapsed().as_secs_f64(); let t0 = now();
        // sm: samples x copies
        self.sm.clear(); self.sm.resize(nn * D, Complex::new(0.0, 0.0));
        for m in 0..nn { for i in 0..D { let at = m as i64 - (TAP0 + i as i32) as i64; if at >= 0 && (at as usize) < nn + 8 { self.sm[m * D + i] = self.s[at as usize]; } } }
        let var: Vec<f32> = (0..nn).map(|m| (1.0 - self.s[m].norm_sqr()).max(0.0)).collect();
        self.w.clear(); self.w.extend((0..nn).map(|m| 1.0 / (state.noise[m] + state.strength[m] * var[m])));
        self.fit.fit(z, &self.sm, D, &self.w, &state.power, R, &mut self.h);
        self.clock[1] += t0.elapsed().as_secs_f64(); let t0 = now();
        let mut power = [0f64; D]; for m in 0..nn { for i in 0..D { power[i] += self.h[m * D + i].norm_sqr() as f64; } }
        let ps: f64 = power.iter().map(|v| v / nn as f64).sum();
        for i in 0..D { state.power[i] = ((power[i] / nn as f64).max(1e-3 * ps)) as f32; }
        self.heard.clear(); let mut left = Vec::with_capacity(nn); let mut sure = Vec::with_capacity(nn);
        for m in 0..nn {
            let mut e = Complex::new(0f32, 0f32); let mut st = 0f32;
            for i in 0..D { e += self.h[m * D + i] * self.sm[m * D + i]; st += self.h[m * D + i].norm_sqr(); }
            self.heard.push(e); state.strength[m] = st;
            let su = if heard { 1.0 } else { (1.0 - var[m]).powi(2) + 0.02 };
            left.push(((z[m] - e).norm_sqr() + if heard { st * var[m] } else { -st * var[m] }) * su); sure.push(su);
        }
        let mean = (0.02 * total).max((left.iter().map(|&v| v as f64).sum::<f64>() / sure.iter().map(|&v| v as f64).sum::<f64>()) as f32);
        smooth(&left, 16, &mut self.tmp); smooth(&sure, 16, &mut self.tmp2);
        for m in 0..nn { state.noise[m] = ((self.tmp[m] * 33.0 + mean * 4.0) / (self.tmp2[m] * 33.0 + 4.0)).max(0.3 * mean) + 0.003 * state.strength[m]; }
        let mut doubt = vec![0f32; nn]; let mut col = vec![0f32; nn];
        // how wrong the path may still be
        let mut seen = vec![vec![]; D];
        for i in 0..D {
            for m in 0..nn { col[m] = self.sm[m * D + i].norm_sqr() / (state.noise[m] + state.strength[m] * var[m]); }
            smooth(&col, REACH, &mut seen[i]);
        }
        for m in 0..nn { let mut dd = 0f32; for i in 0..D { dd += 1.0 / (1.0 / state.power[i] + seen[i][m] * (2 * REACH + 1) as f32); } doubt[m] = dd; }
        self.w.clear(); self.w.extend((0..nn).map(|m| 1.0 / (state.noise[m] + doubt[m])));
        self.clock[2] += t0.elapsed().as_secs_f64(); let t0 = now();
        self.search.run(z, &self.h, D, TAP0, &self.w, prior, q);
        self.clock[3] += t0.elapsed().as_secs_f64(); self.clock[7] += prior.len() as f64;
    }

    /// Soft bits from phase probabilities (prior left in on purpose: the bits of one symbol help each other).
    pub fn bits(m: &Cpm, q: &[f32; M], prior: &[f32; M]) -> [f32; B] {
        let mut out = [0f32; B];
        for j in 0..B {
            let (mut a, mut b) = (0f32, 0f32);
            for ph in 0..M { let v = q[ph] * prior[ph] + 1e-30; if m.bit[ph][j] == 0 { a += v } else { b += v } }
            out[j] = (a / b).ln();
        }
        out
    }

    /// Soft bits -> phase probabilities.
    pub fn phases(m: &Cpm, l: &[f32; B]) -> [f32; M] {
        // both sides worked out directly: 1 - p would lose a small chance altogether
        let mut p = [[0f32; 2]; B]; for j in 0..B { p[j] = [1.0 / (1.0 + (-l[j]).exp()), 1.0 / (1.0 + l[j].exp())]; }
        let mut out = [1f32; M];
        for ph in 0..M { for j in 0..B { out[ph] *= p[j][m.bit[ph][j] as usize]; } }
        out
    }

    /// First look at n symbols using the known ones only: the same for every message size. `len`: how much of the stream has arrived.
    /// `grow`: the stream is the same one as last time, only longer.
    pub fn begin(&mut self, m: &Cpm, st: &Stream, len: usize, n: usize, grow: bool) -> Begun {
        let t0 = now();
        let y = &st.u[..len.min(st.u.len())];
        let mut loud = vec![]; self.loud_a.run(y, grow, &mut loud);
        let mut quiet = std::mem::take(&mut self.quiet); quiet.clear(); quiet.extend(y.iter().zip(&loud).map(|(a, b)| a - b));
        self.clock[4] += t0.elapsed().as_secs_f64(); let t0 = now();
        let mut tuning = self.tune(m, st, &quiet, n);
        self.clock[5] += t0.elapsed().as_secs_f64();
        // the settled part of the last look stands, as long as the tuning has not moved
        let mut kept = std::mem::take(&mut self.kept);
        if !(grow && self.piecewise) { kept = Settled::default(); }
        if kept.n > 0 { if (tuning.0 - kept.tuning.0).abs() < 0.01 * env("HF", 30) as f32 && (tuning.1 - kept.tuning.1).abs() <= env("HL", 0) as i32 * st.lag_step as i32 { tuning = kept.tuning; } else { kept = Settled::default(); } }
        kept.tuning = tuning;
        let mut raw = vec![]; Self::cut(st, y, n, tuning, &mut raw); let mut z = vec![]; Self::cut(st, &quiet, n, tuning, &mut z); self.quiet = quiet;
        let p: Vec<[f32; M]> = (0..n).map(|k| if m.known[k] { let mut r = [0.0; M]; r[m.v[k] as usize] = 1.0; r } else { [1.0 / M as f32; M] }).collect();
        let prior = p.clone(); let mut q = vec![];
        // listened to: from a little before the end of the settled part
        let s0 = kept.n.saturating_sub(back()); let zs = &z[s0 * SPR..]; let over = (kept.n - s0) * SPR;
        let mut state = State::default();
        if kept.n > 0 {
            let nn = zs.len(); let total = zs.iter().map(|v| v.norm_sqr() as f64).sum::<f64>() as f32 / nn as f32;
            state = State { noise: vec![total / 2.0; nn], strength: vec![total / 2.0; nn], power: kept.power, set: true };
            state.noise[..over].copy_from_slice(&kept.noise[s0 * SPR..]); state.strength[..over].copy_from_slice(&kept.strength[s0 * SPR..]);
        }
        self.listen(zs, &p[s0..], &prior[s0..], &mut state, false, &mut q);
        for _ in 0..2 {
            let g = sharpened(&q, &prior[s0..]);
            self.listen(zs, &g, &prior[s0..], &mut state, true, &mut q);
        }
        // the whole look: the settled part as it was, the rest from this time
        let seg = std::mem::take(&mut q); q.extend_from_slice(&kept.q); q.extend_from_slice(&seg[over / SPR..]);
        let join = |a: &[f32], b: &[f32]| { let mut v = a.to_vec(); v.extend_from_slice(&b[over..]); v };
        let power = state.power; let state = State { noise: join(&kept.noise, &state.noise), strength: join(&kept.strength, &state.strength), power, set: true };
        let mut heard = kept.heard.clone(); heard.extend_from_slice(&self.heard[over..]); self.heard = heard;
        if grow && self.piecewise {
            let upto = n.saturating_sub(tail()).max(kept.n);
            kept.q.extend_from_slice(&q[kept.n..upto]); kept.noise.extend_from_slice(&state.noise[kept.n * SPR..upto * SPR]); kept.strength.extend_from_slice(&state.strength[kept.n * SPR..upto * SPR]);
            kept.heard.extend_from_slice(&self.heard[kept.n * SPR..upto * SPR]); kept.n = upto; kept.power = power; self.kept = kept;
        }
        if debug() { let l = { let b = Begun { raw: vec![], p: vec![], prior: prior.clone(), q: q.clone(), state: State::default(), heard: vec![], tuning, n }; Self::first_bits(m, &b) };
            eprintln!("loud power {:e} tuning {:?} n {} begin known_bits {:.1} noise mean {:.4} strength mean {:.4} power {:?} Q[100] {:?}", loud.iter().map(|v| v.norm_sqr() as f64).sum::<f64>() / loud.len() as f64, tuning, n, known_bits(&l), state.noise.iter().sum::<f32>() / state.noise.len() as f32, state.strength.iter().sum::<f32>() / state.strength.len() as f32, state.power, q[100.min(n - 1)]); }
        Begun { raw, p, prior, q, state, heard: self.heard.clone(), tuning, n }
    }

    /// Soft bits of the unknown symbols after a first look, clipped: what talk.fits takes.
    pub fn first_bits(m: &Cpm, b: &Begun) -> Vec<f32> {
        let mut l = vec![];
        for k in 0..b.n { if !m.known[k] { for v in Self::bits(m, &b.q[k], &b.prior[k]) { l.push(v.clamp(-40.0, 40.0)); } } }
        l
    }

    /// Seconds before which a block of this size is not tried.
    pub fn first(&mut self, m: &Cpm) -> f64 {
        if self.loose & FIRST == 0 || self.pad == Pad::Off { return m.first; }
        let need = match self.needs.iter().find(|n| n.0 == m.size) { Some(n) => n.1, None => { let n = Prior::new(self.pad, &self.sent, m.size).need(); self.needs.push((m.size, n)); n } };
        m.first * need / m.code.k as f64
    }

    /// Bits a block of the size last tested with `fits` needs from the signal, going by its message bits as they stand.
    pub fn need(&self, m: &Cpm) -> f64 {
        if self.loose & WORTH == 0 || self.pad == Pad::Off { return m.code.k as f64; }
        let mut p = Prior::new(self.pad, &self.sent, m.size); if p.moves() { p.weigh(Some(&self.sys)); } p.need()
    }

    /// Listen once more, with only what our own signal does not explain taken out.
    fn again(&mut self, begun: &Begun, p: &[[f32; M]], prior: &[[f32; M]], state: &mut State, q: &mut Vec<[f32; M]>) {
        let t0 = now(); let resid: Vec<C32> = begun.raw.iter().zip(&self.heard).map(|(a, b)| a - b).collect(); let mut ld = vec![];
        self.loud_r.run(&resid, false, &mut ld);
        let z: Vec<C32> = begun.raw.iter().zip(&ld).map(|(a, b)| a - b).collect(); self.clock[4] += t0.elapsed().as_secs_f64();
        self.listen(&z, p, prior, state, true, q);
    }

    /// Soft bits of the unknown symbols, less what the decoder itself said before. Those that claim more than they deliver are scaled down until the code's two halves
    /// and the plain bits agree as often as they say they should; sc: the scale so far. Returns the scale used.
    fn soft_bits(&mut self, m: &Cpm, q: &[[f32; M]], prior: &[[f32; M]], unknown: &[usize], before: &[f32], x: &mut [f32], mut sc: f32) -> f32 {
        for (i, &s) in unknown.iter().enumerate() {
            let b = Self::bits(m, &q[s], &prior[s]);
            for j in 0..B { let sign = 1.0 - 2.0 * m.flip[i][j] as f32; x[i * B + j] = (b[j] * sign - before[i * B + j]).clamp(-40.0, 40.0); }
        }
        if self.honest > 0.0 {
            for _ in 0..2 { let r = self.honesty(m, x, sc); sc = (sc * (r.max(0.05) as f32).powf(self.honest)).clamp(0.3, 1.0); }
            for v in x.iter_mut() { *v *= sc; }
        }
        sc
    }

    /// Try to decode a block of m's size from a first look (Cpm.attempt). The body, or None. loops: the most passes; a weak signal gets twice as many.
    ///
    /// Each pass listens with what the decoder said of the symbols, then decodes what was heard. On a weak signal that feeds on itself: the path is fitted to the
    /// receiver's own guesses and then bears them out. So there (`weak`) the path is first refined further, then fitted only to what the decoder says of each symbol
    /// from elsewhere, passed on a little damped. Such a signal also starts low and may stand still for a pass or two before it is read, so it is given up by how much
    /// was heard, not by how fast the decoder gets surer.
    pub fn attempt(&mut self, m: &Cpm, begun: &Begun, loops: usize) -> Option<Vec<u8>> {
        let code = &m.code; let k = code.k; let n = begun.n;
        let mut p = begun.p.clone(); let mut prior = begun.prior.clone(); let mut q = begun.q.clone(); let mut state = begun.state.clone(); self.heard = begun.heard.clone();
        let unknown: Vec<usize> = (0..n).filter(|&i| !m.known[i]).collect(); let d = unknown.len();
        let mut ext = vec![0f32; k]; let mut before = vec![0f32; d * B]; let mut x = vec![0f32; d * B]; let mut c = vec![0f32; 5 * k]; let mut full = vec![0f32; 5 * k];
        let mut trace = String::new(); let mut faint = false; let mut sc = 1f32; let (mut hx, mut hf, mut sc0) = (vec![], vec![], 1f32);
        let mut pad = if self.pad == Pad::Off { None } else { Some(Prior::new(self.pad, &self.sent, m.size)) };
        if let Some(pr) = &pad {
            // the other bits of a symbol gain from a padding bit in it at once
            for (i, &s) in unknown.iter().enumerate() {
                let mut lb = [0f32; B]; for j in 0..B { let o = code.order[i * B + j] as usize; if o < k { let v = pr.l[o].clamp(-30.0, 30.0); before[i * B + j] = v; lb[j] = v * (1.0 - 2.0 * m.flip[i][j] as f32); } }
                if lb != [0.0; B] { prior[s] = Self::phases(m, &lb); p[s] = prior[s]; }
            }
        }
        let need = |loose: u8, pad: &Option<Prior>| match pad { Some(p) if loose & START != 0 => p.need(), _ => k as f64 }; let mut need0 = k as f64; let mut hy = vec![];
        for lp in 0..2 * loops {
            if lp >= loops && !faint { break; }
            if lp > 0 { self.again(begun, &p, &prior, &mut state, &mut q); }
            let t0 = now(); sc = self.soft_bits(m, &q, &prior, &unknown, &before, &mut x, sc);
            if lp == 0 && self.weak && known_bits(&x) < FAINT * d as f64 / m.rate {
                if known_bits(&x) < HEARD[0] * need(self.loose, &pad) { return None; }
                faint = true;
                for _ in 0..4 { let g = sharpened(&q, &prior); self.again(begun, &g, &prior, &mut state, &mut q); }
                sc = self.soft_bits(m, &q, &prior, &unknown, &before, &mut x, sc);
            }
            if lp == 2 && known_bits(&x) < 0.01 * env("KB", 80) as f64 * need(self.loose, &pad) { if debug() { eprintln!("ATT {k} 0{trace}"); } return None; }
            c.iter_mut().for_each(|v| *v = 0.0);
            for i in 0..d * B { c[code.order[i] as usize] += x[i]; }
            match &mut pad {
                None => self.turbo.soft(code, &c, &mut ext, 3, &mut full),
                Some(pr) => {
                    let mut cp = c.clone(); let mut heard: Vec<f32> = (0..k).map(|i| c[i] + ext[i]).collect();
                    for _ in 0..3 {
                        if pr.moves() { pr.weigh(Some(&heard)); }
                        for i in 0..k { cp[i] = c[i] + pr.l[i]; }
                        self.turbo.soft(code, &cp, &mut ext, 1, &mut full);
                        for i in 0..k { heard[i] = full[i] - pr.l[i]; }
                    }
                }
            }
            self.clock[6] += t0.elapsed().as_secs_f64();
            if debug() { trace.push_str(&format!(" {:.3}:{:.3}:{:.2}", known_bits(&x) / k as f64, known_bits(&full[..k]) / k as f64, sc)); }
            let mut bytes = vec![0u8; k / 8];
            for i in 0..k { if full[i] < 0.0 { bytes[i / 8] |= 0x80 >> (i % 8); } }
            let nb = bytes.len(); let sum = ((bytes[nb - 3] as u32) << 16) | ((bytes[nb - 2] as u32) << 8) | bytes[nb - 1] as u32;
            self.checks += 1;
            if sum == crc24(&bytes[..nb - 3]) { self.passes += 1; if debug() { eprintln!("ATT {k} 1{trace}"); } bytes.truncate(nb - 3); return Some(bytes); }
            // is another listen worth it? not if the bits honestly held too little to begin with, nor once the decoder has stopped getting surer
            hx.push(known_bits(&x) / k as f64); hf.push(known_bits(&full[..k]) / k as f64); if lp == 0 { sc0 = sc; }
            if lp == 0 { need0 = need(self.loose, &pad); }
            if self.thrifty {
                // with RISE: of the bits the prior does not supply, how many are known
                if let (Some(p), true) = (&pad, self.loose & RISE != 0) { let nd = p.need(); hy.push(hx[lp] * k as f64 / nd); hf[lp] = 1.0 - (1.0 - hf[lp]) * k as f64 / nd; } else { hy.push(hx[lp]); }
                let j = lp; let top = hf.iter().cloned().fold(0.0, f64::max);
                let go = if faint {
                    // enough heard; and from the fifth pass on, in the last three something has also reached a new high, unless the message is as good as known
                    let bar = match j { 0 => HEARD[0], 2 => HEARD[1], 4 => HEARD[2], _ => 0.0 };
                    let high = |v: &[f64]| v.iter().cloned().fold(0.0, f64::max); let fresh = |v: &[f64]| high(&v[j - 2..]) - high(&v[..j - 2]) >= 0.02;
                    hx[j] * k as f64 >= bar * need0 && (j < 4 || hf[j] >= 0.95 || fresh(&hx) || fresh(&hf))
                } else { hx[0] * k as f64 >= 0.75 * need0 && sc0 >= 0.35 && (j < 2 || hf[j] >= 0.85 || (hf[j] - hf[j - 2..].iter().cloned().fold(1.0, f64::min) >= 0.05 && hf[j] >= top) || hy[j] - hy[j - 2] >= 0.05) };
                if !go { if debug() { eprintln!("ATT {k} 0{trace}"); } return None; }
            }
            for (i, &s) in unknown.iter().enumerate() {
                let mut lb = [0f32; B]; let mut ln = [0f32; B];
                for j in 0..B {
                    let sign = 1.0 - 2.0 * m.flip[i][j] as f32; let nw = full[code.order[i * B + j] as usize].clamp(-30.0, 30.0);
                    let bf = (nw - x[i * B + j]).clamp(-30.0, 30.0) * if faint { DAMP } else { 1.0 }; before[i * B + j] = bf; lb[j] = bf * sign; ln[j] = nw * sign;
                }
                prior[s] = Self::phases(m, &lb); p[s] = if faint { prior[s] } else { Self::phases(m, &ln) };
            }
        }
        if debug() { eprintln!("ATT {k} 0{trace}"); }
        None
    }

    /// x: soft bits of the unknown symbols, signs already set right for m. Scaled by `scale`, how often do the code's two halves and the plain bits
    /// agree, against how often they claim to? 1: the bits are as sure as they say; less: they claim too much.
    pub fn honesty(&mut self, m: &Cpm, x: &[f32], scale: f32) -> f64 {
        let code = &m.code; let k = code.k; let mut c = vec![0f32; 5 * k];
        for (i, &v) in x.iter().enumerate() { c[code.order[i] as usize] += v * scale; }
        let (mut a, mut b) = (vec![], vec![]); self.turbo.halves(code, &c, &mut a, &mut b);
        let th = |v: f32| (v / 2.0).tanh() as f64; let (mut s, mut ss) = (0f64, 0f64);
        for i in 0..k { let (u, a, b) = (th(c[i]), th(a[i]), th(b[i])); for (p, q) in [(u, a), (u, b), (a, b)] { s += p * q; ss += p * p * q * q; } }
        s / (ss + 1e-9)
    }

    /// l: soft bits of the unknown symbols. How surely are they a block of m's size? (standard deviations above chance, bits known so far). talk.fits
    pub fn fits(&mut self, m: &Cpm, l: &[f32]) -> (f32, f64) {
        let code = &m.code; let k = code.k; let d = l.len() / B;
        let mut x = vec![0f32; d * B]; let mut c = vec![0f32; 5 * k];
        for i in 0..d { for j in 0..B { let v = l[i * B + j] * (1.0 - 2.0 * m.flip[i][j] as f32); x[i * B + j] = v; c[code.order[i * B + j] as usize] += v; } }
        let (mut a, mut b) = (vec![], vec![]); self.turbo.halves(code, &c, &mut a, &mut b);
        if self.loose & WORTH != 0 { self.sys.clear(); self.sys.extend_from_slice(&c[..k]); }
        let th = |v: f32| (v / 2.0).tanh();
        let (mut s, mut ss) = ([0f64; 3], [0f64; 3]);
        for i in 0..k {
            let (u, a, b) = (th(c[i]) as f64, th(a[i]) as f64, th(b[i]) as f64);
            for (j, (p, q)) in [(u, a), (u, b), (a, b)].into_iter().enumerate() { s[j] += p * q; ss[j] += p * p * q * q; }
        }
        let g: f64 = (0..3).map(|j| s[j] / (ss[j] + 1e-9).sqrt()).sum::<f64>() / 3f64.sqrt();
        self.last = [s[0], s[1], s[2], ss[0], ss[1], ss[2]];
        (g as f32, known_bits(&x))
    }
}

/// Is a full try worth the computing? g: sureness of the size; have: bits heard / bits needed (talk.worth).
pub fn worth(g: f32, have: f64, size: usize) -> bool {
    static V: std::sync::OnceLock<(f32, f64, f64)> = std::sync::OnceLock::new(); let &(wg, ws, wb) = V.get_or_init(|| (0.1 * (env("WG", 100) as f32 - 100.0), 0.01 * env("WH", 70) as f64, 0.01 * env("WHB", 88) as f64));
    // a big block of ours shows its size plainly well before it can be read; a small one hardly at all
    g > wg.max(0.06 * ((8 * size + 24) as f32).sqrt() - 1.0) && have > (if size < 200 { ws } else { wb }) && (have < 3.0 || g > 6.0)
}
