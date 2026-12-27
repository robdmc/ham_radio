//! The signal's shape for every recent history of phases, and the search over those histories that gives each symbol's odds (cpm.py: table, maps, search, believed).
//! Laid out for speed: histories are indexed by their three actual phases (oldest p0, p1, newest p2), so every inner loop runs over eight neighbours in memory.
use crate::C32;
use num_complex::Complex;
use std::sync::OnceLock;
use tx::cpm::{area, DEC, L, M, SPS};

pub const EDGE: usize = 4;
pub const K: usize = 64; // histories relative to the oldest phase: M ^ L
pub const SPR: usize = SPS / DEC; // receiver samples per symbol
pub const NX: usize = SPR + 2 * EDGE; // samples of a history's shape
const BLOCK: usize = 192; // symbols searched at a time
const WARM: usize = 32; // symbols beyond a block that the backward pass starts from

pub struct Shapes {
    pub x: [[C32; NX]; K],                  // by relative history d0 * M + d1
    xr: [[f32; K]; NX], xi: [[f32; K]; NX], // the same, by sample
    rot: [C32; M],
    place: [u16; M * M * M],                // [p1][p2][p0] -> index into [p0][relative history]
    // for the average signal: the oldest step's part (with the turn of p0) and the newest step's part, per sample of a symbol
    e0: [[[C32; M]; M]; SPR], e1: [[[C32; M]; M]; SPR], // e0[j][p1][p0], e1[j][p1][p2]
}

pub fn shapes() -> &'static Shapes {
    static S: OnceLock<Box<Shapes>> = OnceLock::new();
    S.get_or_init(|| {
        assert!(L == 2 && M == 8);
        let q = area(); let done = |n: i64| if n < 0 { 0.0 } else if n as usize >= q.len() { 1.0 } else { q[n as usize] };
        let pi = std::f64::consts::PI; let cis = |ph: f64| Complex::new(ph.cos() as f32, ph.sin() as f32); let z = Complex::new(0f32, 0f32);
        let at = |j: usize| j as i64 * DEC as i64 - (EDGE * DEC) as i64 + (DEC / 2) as i64;
        let step = |d: usize| (2 * d as i64 - (M as i64 - 1)) as f64; // tone of a step of d phases
        let mut s = Box::new(Shapes { x: [[z; NX]; K], xr: [[0.0; K]; NX], xi: [[0.0; K]; NX], rot: [z; M], place: [0; M * M * M], e0: [[[z; M]; M]; SPR], e1: [[[z; M]; M]; SPR] });
        for i in 0..K {
            let (d0, d1) = (i / M, i % M);
            for j in 0..NX {
                let n = at(j);
                let v = cis(pi / M as f64 * (step((d1 + M - d0) % M) * done(n) + step(d0) * done(n + SPS as i64) + (M as f64 - 1.0) * n as f64 / SPS as f64));
                s.x[i][j] = v; s.xr[j][i] = v.re; s.xi[j][i] = v.im;
            }
        }
        for r in 0..M { s.rot[r] = cis(2.0 * pi * r as f64 / M as f64); }
        for p1 in 0..M { for p2 in 0..M { for p0 in 0..M { s.place[(p1 * M + p2) * M + p0] = (p0 * K + ((p1 + M - p0) % M) * M + (p2 + M - p0) % M) as u16; } } }
        for j in 0..SPR {
            let n = at(EDGE + j);
            for p1 in 0..M {
                for p in 0..M {
                    // oldest step p -> p1, with p's own turn and the steady turn of the middle tone; newest step p1 -> p
                    s.e0[j][p1][p] = cis(2.0 * pi * p as f64 / M as f64 + pi / M as f64 * (step((p1 + M - p) % M) * done(n + SPS as i64) + (M as f64 - 1.0) * n as f64 / SPS as f64));
                    s.e1[j][p1][p] = cis(pi / M as f64 * step((p + M - p1) % M) * done(n));
                }
            }
        }
        s
    })
}

/// Average signal given independent phase probabilities p (symbols x M): SPR samples per symbol (cpm.believed).
pub fn believed(p: &[[f32; M]], out: &mut Vec<C32>) {
    let sh = shapes(); let n = p.len(); out.clear(); out.resize(n * SPR, Complex::new(0.0, 0.0));
    let flat = [1.0 / M as f32; M];
    for k in 0..n {
        let p0 = if k >= 2 { &p[k - 2] } else { &flat }; let p1 = if k >= 1 { &p[k - 1] } else { &flat }; let p2 = &p[k];
        for j in 0..SPR {
            let (e0, e1) = (&sh.e0[j], &sh.e1[j]); let mut acc = Complex::new(0f32, 0f32);
            for m in 0..M {
                if p1[m] == 0.0 { continue; }
                let (mut u, mut v) = (Complex::new(0f32, 0f32), Complex::new(0f32, 0f32));
                for q in 0..M { u += e0[m][q] * p0[q]; v += e1[m][q] * p2[q]; }
                acc += u * v * p1[m];
            }
            out[k * SPR + j] = acc;
        }
    }
}

/// exp(x) for x <= 0, to about 1 part in 10^6; 0 below -70.
#[inline(always)]
fn exp_neg(x: f32) -> f32 {
    let t = x * std::f32::consts::LOG2_E; let fi = (t - 0.5).ceil(); // nearest whole number
    let y = (t - fi) * std::f32::consts::LN_2; // within +-0.35
    let p = 1.0 + y * (1.0 + y * (0.5 + y * (1.0 / 6.0 + y * (1.0 / 24.0 + y * (1.0 / 120.0 + y * (1.0 / 720.0))))));
    let e = f32::from_bits((((fi as i32) + 127).max(1) as u32) << 23);
    if x > -70.0 { p * e } else { 0.0 }
}

#[inline(always)]
fn dot8(a: &[f32; 8], b: &[f32; 8]) -> f32 {
    let mut p = [0f32; 8]; for i in 0..8 { p[i] = a[i] * b[i]; }
    ((p[0] + p[4]) + (p[1] + p[5])) + ((p[2] + p[6]) + (p[3] + p[7]))
}

#[inline(always)]
fn sum64(a: &[f32; 64]) -> f32 {
    let mut p = [0f32; 8]; for c in a.chunks_exact(8) { for i in 0..8 { p[i] += c[i]; } }
    ((p[0] + p[4]) + (p[1] + p[5])) + ((p[2] + p[6]) + (p[3] + p[7]))
}

#[derive(Default)]
pub struct Search { g: Vec<f32>, a: Vec<[f32; K]>, raw: Vec<f32> }

impl Search {
    /// Branch strengths of symbol k, every history, into g ([p1][p2][p0]); the largest is 1.
    #[inline(never)]
    fn branches(raw: &mut [f32], g: &mut [f32], k: usize, y: &[C32], h: &[C32], d: usize, d0: i32, w: &[f32]) {
        let sh = shapes(); let (mut cr, mut ci, mut e) = ([0f32; K], [0f32; K], [0f32; K]);
        for j in 0..SPR {
            let m = k * SPR + j; if m >= y.len() { continue; }
            let hm = &h[m * d..(m + 1) * d]; let (mut sr, mut si) = ([0f32; K], [0f32; K]);
            for t in 0..d {
                let idx = (j as i32 - t as i32 - d0 + EDGE as i32) as usize; let (xr, xi) = (&sh.xr[idx], &sh.xi[idx]); let (hr, hi) = (hm[t].re, hm[t].im);
                for i in 0..K { sr[i] += hr * xr[i] - hi * xi[i]; si[i] += hr * xi[i] + hi * xr[i]; }
            }
            let wm = w[m]; let (yr, yi) = (y[m].re * wm, y[m].im * wm);
            for i in 0..K { cr[i] += yr * sr[i] + yi * si[i]; ci[i] += yi * sr[i] - yr * si[i]; e[i] += wm * (sr[i] * sr[i] + si[i] * si[i]); }
        }
        let mut tops = [f32::MIN; 16];
        for r in 0..M {
            let (rr, ri) = (2.0 * sh.rot[r].re, 2.0 * sh.rot[r].im); let o = &mut raw[r * K..(r + 1) * K];
            for i in 0..K { o[i] = cr[i] * rr + ci[i] * ri - e[i]; }
            for c in o.chunks_exact(16) { for l in 0..16 { tops[l] = if c[l] > tops[l] { c[l] } else { tops[l] }; } }
        }
        let mut top = f32::MIN; for l in 0..16 { if tops[l] > top { top = tops[l]; } }
        for v in raw.iter_mut() { *v = exp_neg(*v - top); }
        for (o, &p) in g.iter_mut().zip(sh.place.iter()) { *o = raw[p as usize]; }
    }

    /// Probabilities of each symbol's phase, its own prior left out, from all histories forwards and backwards (cpm.search).
    /// y: samples; h: samples x d copies, the first d0 samples from nominal; w: 1 / noise; prior: symbols x M.
    /// Done a block of symbols at a time; the backward pass of each block starts a little beyond it, where it no longer matters how.
    pub fn run(&mut self, y: &[C32], h: &[C32], d: usize, d0: i32, w: &[f32], prior: &[[f32; M]], out: &mut Vec<[f32; M]>) {
        let n = prior.len(); const G: usize = M * K;
        self.g.clear(); self.g.resize((BLOCK + WARM) * G, 0.0); self.a.clear(); self.a.resize(BLOCK, [0.0; K]); self.raw.clear(); self.raw.resize(G, 0.0);
        out.clear(); out.resize(n, [0.0; M]);
        let mut a = [1.0 / K as f32; K]; // [p1][p0]: the two phases in play, newest first
        let mut have = 0; // symbols whose branches are worked out
        let mut b0 = 0;
        while b0 < n {
            let b1 = (b0 + BLOCK).min(n); let w1 = (b1 + WARM).min(n);
            // branches of b0..w1 sit at (k - b0) * G; those of the last block's run-on are moved to the front
            if b0 > 0 { let keep = have - b0; self.g.copy_within((BLOCK * G)..(BLOCK + keep) * G, 0); }
            for k in have.max(b0)..w1 { let lo = (k - b0) * G; Self::branches(&mut self.raw, &mut self.g[lo..lo + G], k, y, h, d, d0, w); }
            have = w1;
            for k in b0..b1 {
                let g = &self.g[(k - b0) * G..(k - b0 + 1) * G]; let pk = &prior[k]; let dk = &mut self.a[k - b0]; let mut an = [0f32; K];
                for p1 in 0..M {
                    let ap: &[f32; M] = a[p1 * M..(p1 + 1) * M].try_into().unwrap();
                    for p2 in 0..M { let v = dot8(ap, g[(p1 * M + p2) * M..(p1 * M + p2 + 1) * M].try_into().unwrap()); dk[p1 * M + p2] = v; an[p2 * M + p1] = v * pk[p2]; }
                }
                let s = 1.0 / (sum64(&an) + 1e-30); for i in 0..K { a[i] = an[i] * s + 1e-25; }
            }
            let mut b = [1.0 / K as f32; K]; // [p1][p2]: the two phases in play, oldest first
            for k in (b0..w1).rev() {
                let g = &self.g[(k - b0) * G..(k - b0 + 1) * G]; let pk = &prior[k]; let mut t = [0f32; K];
                if k < b1 {
                    let dk = &self.a[k - b0]; let mut o = [0f32; M];
                    for p1 in 0..M { for p2 in 0..M { o[p2] += dk[p1 * M + p2] * b[p1 * M + p2]; } }
                    let s = 1.0 / (o.iter().sum::<f32>() + 1e-30); for i in 0..M { out[k][i] = o[i] * s; }
                }
                for p1 in 0..M {
                    let tp: &mut [f32; M] = (&mut t[p1 * M..(p1 + 1) * M]).try_into().unwrap();
                    for p2 in 0..M { let gg: &[f32; M] = g[(p1 * M + p2) * M..(p1 * M + p2 + 1) * M].try_into().unwrap(); let sc = b[p1 * M + p2] * pk[p2]; for p0 in 0..M { tp[p0] += gg[p0] * sc; } }
                }
                let s = 1.0 / (sum64(&t) + 1e-30);
                for p1 in 0..M { for p0 in 0..M { b[p0 * M + p1] = t[p1 * M + p0] * s + 1e-25; } }
            }
            b0 = b1;
        }
    }
}
