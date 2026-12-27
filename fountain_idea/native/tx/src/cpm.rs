//! The signal (cpm.py, kind "8hs2"): 8 tones, 30 samples per symbol at 8 kHz, the frequency gliding by a half sine over two symbols.
use crate::code::{crc24, Code};
use crate::npr::Rng;
use num_complex::Complex;
use std::f64::consts::PI;

pub const FS: f64 = 8000.0;
pub const M: usize = 8;
pub const SPS: usize = 30;
pub const DEC: usize = 10;
pub const L: usize = 2;
pub const B: usize = 3;

const RUN: usize = 5; // known symbols per run
const EVERY: usize = 40; // their spacing, on average
const OPENING: usize = 20; // known symbols at the start
const ALIKE: [u8; RUN] = [0, 3, 1, 1, 1]; // what every known run holds

/// The pulse, sample by sample, adding up to 1.
fn pulse() -> Vec<f64> {
    let g: Vec<f64> = (0..L * SPS).map(|n| (PI * ((n as f64 + 0.5) / SPS as f64 - L as f64 / 2.) / 2.).cos()).collect();
    let sum: f64 = g.iter().sum();
    g.iter().map(|x| x / sum).collect()
}

/// How much of a symbol's phase step is done, n samples after it starts.
pub fn area() -> Vec<f64> {
    pulse().iter().scan(0., |s, g| { *s += g; Some(*s) }).collect()
}

/// Phases v (0..M-1) -> constant-power baseband at 8 kHz, (len + 1) * SPS samples; symbol k's glide starts at sample k * SPS.
pub fn wave(v: &[u8]) -> Vec<Complex<f32>> {
    let g = pulse();
    let mut x = vec![0f64; (v.len() + 1) * SPS];
    let mut was = 0u8;
    for (k, &p) in v.iter().enumerate() {
        let a = 2. * (p.wrapping_sub(was) % M as u8) as f64 - (M - 1) as f64;
        was = p;
        for (o, g) in x[k * SPS..].iter_mut().zip(&g) {
            *o += a * g;
        }
    }
    let mut sum = 0.;
    x.iter()
        .map(|d| {
            sum += d;
            let (s, c) = (PI / M as f64 * sum).sin_cos();
            Complex::new(c as f32, s as f32)
        })
        .collect()
}

#[derive(Clone, Debug)]
pub struct Cpm {
    /// Useful bytes.
    pub size: usize,
    /// Length of the whole signal, after which the sender gives up.
    pub seconds: f64,
    /// Symbols per second.
    pub rate: f64,
    /// Seconds before which there is no point in trying to decode.
    pub first: f64,
    /// Which symbols are known in advance; their phases are in `v` (`v` elsewhere is filler).
    pub known: Vec<bool>,
    pub v: Vec<u8>,
    /// Where the data symbols are.
    pub data: Vec<u32>,
    /// Where the known runs start (the opening counts as several).
    pub starts: Vec<u32>,
    /// Scrambling, per data symbol.
    pub flip: Vec<[u8; 3]>,
    pub code: Code,
    /// Known symbols per run.
    pub run: usize,
    /// Phase -> the three bits it stands for, as a number (Gray code); its inverse; and the bits, highest first.
    pub label: [u8; 8],
    pub place: [u8; 8],
    pub bit: [[u8; 3]; 8],
}

impl Cpm {
    /// size: useful bytes; longest: seconds until the sender gives up.
    pub fn new(size: usize, longest: f64) -> Cpm {
        let rate = FS / SPS as f64;
        let n = (longest * rate) as usize;
        assert!(n > OPENING, "longest is too short");
        let mut rng = Rng::new(5);
        let mut known = vec![false; n];
        known[..OPENING].fill(true);
        let mut k = OPENING;
        let jitter = EVERY as i64 / 4;
        while k < n {
            k += (EVERY - RUN).wrapping_add_signed(rng.integers(-jitter, jitter + 1) as isize);
            known[k.min(n)..(k + RUN).min(n)].fill(true);
            k += RUN;
        }
        let mut v: Vec<u8> = (0..n).map(|_| rng.integers(0, M as i64) as u8).collect();
        let data: Vec<u32> = (0..n).filter(|&i| !known[i]).map(|i| i as u32).collect();
        let bits = 8 * size + 24;
        let code = Code::new(bits, B * data.len());
        let first = bits as f64 / 0.93 / B as f64 / rate / (1. - (n - data.len()) as f64 / n as f64);
        let starts: Vec<u32> = (0..OPENING)
            .step_by(RUN)
            .chain((OPENING..n.saturating_sub(RUN)).filter(|&i| known[i] && !known[i - 1]))
            .map(|i| i as u32)
            .collect();
        for &i in &starts {
            v[i as usize..i as usize + RUN].copy_from_slice(&ALIKE);
        }
        let flip = (0..data.len()).map(|_| std::array::from_fn(|_| rng.integers(0, 2) as u8)).collect();
        let label: [u8; 8] = std::array::from_fn(|i| (i ^ i >> 1) as u8);
        let mut place = [0; 8];
        for (i, &g) in label.iter().enumerate() {
            place[g as usize] = i as u8;
        }
        let bit = label.map(|g| [g >> 2 & 1, g >> 1 & 1, g & 1]);
        Cpm { size, seconds: n as f64 / rate, rate, first, known, v, data, starts, flip, code, run: RUN, label, place, bit }
    }

    /// The phases to send for a block of `size` bytes.
    pub fn symbols(&self, body: &[u8]) -> Vec<u8> {
        assert_eq!(body.len(), self.size);
        let crc = crc24(body).to_be_bytes();
        let u: Vec<u8> = body.iter().chain(&crc[1..]).flat_map(|&x| (0..8).rev().map(move |i| x >> i & 1)).collect();
        let c = self.code.send(&u);
        let mut v = self.v.clone();
        for ((&at, c), f) in self.data.iter().zip(c.chunks_exact(B)).zip(&self.flip) {
            v[at as usize] = self.place[((c[0] ^ f[0]) << 2 | (c[1] ^ f[1]) << 1 | (c[2] ^ f[2])) as usize];
        }
        v
    }

    /// The whole signal at 8 kHz.
    pub fn send(&self, body: &[u8]) -> Vec<Complex<f32>> {
        let mut w = wave(&self.symbols(body));
        w.truncate(self.known.len() * SPS);
        w
    }
}
