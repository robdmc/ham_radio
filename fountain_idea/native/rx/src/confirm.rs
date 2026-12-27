//! Second look at a place the search points to (find.confirm): the signal there is cut out on its own, loud narrow spots are taken out of it, and the known
//! runs are added in step for half a second at a time. That settles whether a signal of ours is there, and places it to about 1 Hz and 1 ms.
//! A place that looks promising but is not yet sure is watched: looked at again with each further half second, up to 8 s.
use crate::band::{Band, CH_RATE};
use crate::dsp::Loud;
use crate::search::{gamma_isf, pattern};
use crate::track::{band_filter, feed, mixed, STREAM_LEAD, STREAM_RATE};
use crate::C32;
use num_complex::Complex;

pub const SURE: f32 = 1.5; // how far over its own bar a second look must be
pub fn hope() -> f32 { static H: std::sync::OnceLock<f32> = std::sync::OnceLock::new(); *H.get_or_init(|| std::env::var("HOPE").ok().and_then(|v| v.parse().ok()).unwrap_or(0.75)) }
pub const HOPE: f32 = 0.75; // below this share of the bar, a place is not looked at again until the search points to it once more
const FRAME: usize = 36; // stream samples in a known run with its edges
const PER: usize = 6; // stream samples per symbol
const NL: usize = 25; // timings tried: +-7.5 ms in steps of one stream sample
const NF: usize = 61; // tunings tried: +-30 Hz in 1 Hz steps
const BLK: usize = 4; // stream samples added before the tuning is applied
const HALF: usize = STREAM_RATE as usize / 2; // stream samples in half a second

#[derive(Clone, Copy, Debug)]
pub struct Found { pub start: f64, pub chan: usize, pub df: f64, pub over: f32, pub secs: f32 } // start: channel sample (may be between two); df: Hz from the channel's middle

/// What every second look shares.
/// The known runs: what a track needs to tell whether its signal is still there.
pub struct Runs { tmpl: Vec<C32>, all: Vec<usize>, dof: f32 }

pub struct Confirm { pub runs: std::sync::Arc<Runs>, tmpl: Vec<C32>, starts: Vec<usize>, need: Vec<f32>, fir: Vec<f32>, dof: f32, turn: Vec<C32>, sum: Vec<C32>, quiet: Vec<C32>, pre: Vec<f64> }

/// One place being looked at.
pub struct Watch { pub chan: usize, pub df: f64, pub k0: usize, u: Vec<C32>, taps: Vec<C32>, loud: Loud, j: Vec<f32>, pub groups: usize, r: usize, pub over: f32, pub hit: f32 } // hit: how far over the bar the search's own find was

impl Confirm {
    pub fn new() -> Confirm {
        let big = tx::sizes::model(*tx::sizes::SIZES.last().unwrap()); let fir = band_filter();
        let all: Vec<usize> = big.starts.iter().map(|&s| s as usize).collect();
        let starts = big.starts.iter().map(|&s| s as usize).filter(|&s| ((s + big.run) as f64) < 8.0 * big.rate).collect();
        // turn[f][b]: tuning f's turn from block to block within a run
        let mut turn = vec![]; for f in 0..NF { for b in 0..FRAME / BLK { let ph = -2.0 * std::f64::consts::PI * (f as f64 - (NF / 2) as f64) * (b * BLK) as f64 / STREAM_RATE; turn.push(Complex::new(ph.cos() as f32, ph.sin() as f32)); } }
        // independent noise samples in a run's worth of stream: its length times the share of the stream's width that the filter lets through
        let dof = FRAME as f32 * (CH_RATE * fir.iter().map(|h| (h * h) as f64).sum::<f64>() / STREAM_RATE) as f32;
        let tmpl: Vec<C32> = pattern(PER as f64, FRAME, true).iter().map(|v| v.conj()).collect();
        Confirm { runs: std::sync::Arc::new(Runs { tmpl: tmpl.clone(), all, dof }), tmpl, starts, need: (1..=16).map(|k| gamma_isf(1e-10, k) as f32).collect(), fir, dof, turn, sum: vec![], quiet: vec![], pre: vec![] }
    }

    /// k0: channel sample where the signal seems to start; chan, df: its channel and Hz from that channel's middle. None if the band no longer holds that moment.
    pub fn watch(&self, band: &Band, chan: usize, df: f64, k0: usize) -> Option<Watch> {
        if k0 < 2 * STREAM_LEAD + 64 || band.count + 2 * STREAM_LEAD + 64 > k0 + band.keep { return None; }
        Some(Watch { chan, df, k0, u: vec![], taps: mixed(&self.fir, df), loud: Loud::new(STREAM_RATE), j: vec![0.0; NL * NF], groups: 0, r: 0, over: 0.0, hit: 0.0 })
    }

    /// Take in the half seconds that have arrived since last time. Some: a signal is there. Otherwise see w.over and w.groups (16: nothing more to come).
    pub fn look(&mut self, band: &Band, w: &mut Watch) -> Option<Found> {
        let pi = std::f64::consts::PI; let nb = FRAME / BLK; let half = (NL / 2) as i64;
        if band.count + 2 * STREAM_LEAD + 64 > w.k0 + band.keep { w.groups = 16; return None; }
        feed(band, w.chan, w.df, w.k0 as i64, &w.taps, 0, &mut w.u);
        let n = w.u.len(); if n < STREAM_LEAD + (w.groups + 1) * HALF + half as usize + FRAME { return None; }
        w.loud.run(&w.u, true, &mut self.quiet); for i in 0..n { self.quiet[i] = w.u[i] - self.quiet[i]; }
        self.pre.clear(); self.pre.push(0.0); let mut acc = 0f64; for v in &self.quiet { acc += v.norm_sqr() as f64; self.pre.push(acc); }
        let mut q = [Complex::new(0f32, 0f32); FRAME / BLK]; let mut best: Option<Found> = None;
        while w.groups < 16 && n >= STREAM_LEAD + (w.groups + 1) * HALF + half as usize + FRAME {
            let g = w.groups; self.sum.clear(); self.sum.resize(NL * NF, Complex::new(0.0, 0.0)); let mut count = 0;
            while w.r < self.starts.len() && self.starts[w.r] * PER < (g + 1) * HALF {
                let s = self.starts[w.r]; let a0 = STREAM_LEAD + s * PER; w.r += 1; count += 1;
                let mut ft = [Complex::new(0f32, 0f32); NF];
                for f in 0..NF { let ph = -2.0 * pi * (f as f64 - (NF / 2) as f64) * ((s * PER) as f64 + 1.5) / STREAM_RATE; ft[f] = Complex::new(ph.cos() as f32, ph.sin() as f32); }
                for li in 0..NL {
                    let a = (a0 as i64 + li as i64 - half) as usize; let x = &self.quiet[a..a + FRAME];
                    let scale = 1.0 / (((self.pre[a + FRAME] - self.pre[a]) as f32) / self.dof + 1e-20).sqrt(); // the size a chance fit would have here
                    for b in 0..nb { let mut acc = Complex::new(0f32, 0f32); for i in 0..BLK { acc += x[b * BLK + i] * self.tmpl[b * BLK + i]; } q[b] = acc * scale; }
                    for f in 0..NF {
                        let mut acc = Complex::new(0f32, 0f32); let tr = &self.turn[f * nb..(f + 1) * nb];
                        for b in 0..nb { acc += q[b] * tr[b]; }
                        self.sum[li * NF + f] += acc * ft[f];
                    }
                }
            }
            let mut top = (0f32, 0usize);
            for i in 0..NL * NF { w.j[i] += self.sum[i].norm_sqr() / count.max(1) as f32; if w.j[i] > top.0 { top = (w.j[i], i); } }
            w.over = top.0 / self.need[g]; w.groups += 1;
            if w.over > best.map_or(SURE, |b| b.over) {
                let (li, f) = (top.1 / NF, top.1 % NF);
                best = Some(Found { start: w.k0 as f64 + 2.0 * (li as f64 - half as f64), chan: w.chan, df: w.df + f as f64 - (NF / 2) as f64, over: w.over, secs: best.map_or((g + 1) as f32 / 2.0, |b| b.secs) });
            }
        }
        best
    }
}

impl Runs {
    /// Is the signal still there? u: a track's stream; block: which four seconds of the signal (0: the first); lag (stream samples) and f (Hz): the receiver's tuning.
    /// How well the known runs of those four seconds fit, added in step by half seconds: about 8 on noise (up to 16 or so by chance), far more when the signal is there.
    /// None if the stream does not reach the end of the block yet.
    pub fn present(&self, u: &[C32], block: usize, lag: i32, f: f32) -> Option<f32> {
        let pi = std::f64::consts::PI; let end = STREAM_LEAD + (8 * block + 8) * HALF + FRAME + 8; if u.len() < end { return None; }
        let (nl, nf) = (5usize, 5usize); let mut tot = vec![0f32; nl * nf]; let mut r = self.all.partition_point(|&s| s * PER < 8 * block * HALF);
        for g in 8 * block..8 * block + 8 {
            let mut sum = vec![Complex::new(0f32, 0f32); nl * nf]; let mut count = 0;
            while r < self.all.len() && self.all[r] * PER < (g + 1) * HALF {
                let s = self.all[r]; r += 1; count += 1;
                for li in 0..nl {
                    let a = (STREAM_LEAD as i64 + (s * PER) as i64 + lag as i64 + li as i64 - 2) as usize; let x = &u[a..a + FRAME];
                    let e: f32 = x.iter().map(|v| v.norm_sqr()).sum(); let scale = 1.0 / (e / self.dof + 1e-20).sqrt();
                    for fi in 0..nf {
                        let w = -2.0 * pi * (f as f64 + 0.5 * (fi as f64 - 2.0)) / STREAM_RATE; let mut acc = Complex::new(0f32, 0f32);
                        for b in 0..FRAME / BLK { let mut q = Complex::new(0f32, 0f32); for i in 0..BLK { q += x[b * BLK + i] * self.tmpl[b * BLK + i]; } let ph = w * (s * PER + b * BLK) as f64; acc += q * Complex::new(ph.cos() as f32, ph.sin() as f32); }
                        sum[li * nf + fi] += acc * scale;
                    }
                }
            }
            for i in 0..nl * nf { tot[i] += sum[i].norm_sqr() / count.max(1) as f32; }
        }
        Some(tot.iter().cloned().fold(0.0, f32::max))
    }
}
